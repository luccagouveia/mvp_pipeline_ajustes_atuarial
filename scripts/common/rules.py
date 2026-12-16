"""Regras de negócio atuariais e validações compartilhadas entre pipelines."""

from __future__ import annotations

from typing import Any, Iterable

import numpy as np
import pandas as pd


def resolver_coluna_ingresso(df: pd.DataFrame) -> str:
    """Identifica o nome da coluna de data de ingresso no ente."""
    if "DT_ING_ENTE" in df.columns:
        return "DT_ING_ENTE"
    if "DATA DE INGRESSO NO ENTE" in df.columns:
        return "DATA DE INGRESSO NO ENTE"
    raise KeyError(
        "Nenhuma coluna de data de ingresso encontrada: 'DT_ING_ENTE' ou 'DATA DE INGRESSO NO ENTE'"
    )


def ajustar_dt_ing_ente(
    df: pd.DataFrame,
    col_nasc: str,
    cfg: dict[str, Any],
) -> tuple[pd.DataFrame, pd.Series, str]:
    """Garante idade mínima no ingresso no ente, recalculando datas nulas ou abaixo do piso."""
    col_ingresso = resolver_coluna_ingresso(df)
    idade_min = int(cfg["parametros_atuariais"]["idade_minima_ingresso"])
    idade_padrao = int(cfg["parametros_atuariais"]["idade_padrao_ajuste_ente"])
    dt_limite = pd.Timestamp(cfg["competencia"]["dt_limite_ingresso"])

    df_out = df.copy()
    df_out[col_ingresso] = pd.to_datetime(df_out[col_ingresso], errors="coerce")
    df_out[col_nasc] = pd.to_datetime(df_out[col_nasc], errors="coerce")

    df_out["IDADE_ORIGINAL"] = (df_out[col_ingresso] - df_out[col_nasc]).dt.days // 365

    mask_ajuste = df_out[col_ingresso].isna() | (df_out["IDADE_ORIGINAL"] < idade_min)
    novos_dt = df_out.loc[mask_ajuste, col_nasc] + pd.DateOffset(years=idade_padrao)
    novos_dt = novos_dt.where(novos_dt <= dt_limite, dt_limite)
    df_out.loc[mask_ajuste, col_ingresso] = novos_dt

    df_out["IDADE_AJUSTADA"] = (df_out[col_ingresso] - df_out[col_nasc]).dt.days // 365
    return df_out, mask_ajuste, col_ingresso


def _to_datetime_flex(serie: pd.Series) -> pd.Series:
    """Converte série para datetime suportando formatos ISO e DD/MM/AAAA."""
    if pd.api.types.is_datetime64_any_dtype(serie):
        return serie
    return pd.to_datetime(serie, errors="coerce", format="mixed", dayfirst=True)


def ajustar_dt_ing_serv_pub(
    df: pd.DataFrame,
    col_nasc: str,
    col_ente: str,
    campos_posteriores: Iterable[str],
    cfg: dict[str, Any],
) -> tuple[pd.DataFrame, dict[str, int], pd.Series]:
    """Normaliza DT_ING_SERV_PUB e eventuais datas posteriores mantendo coerência com DT_ING_ENTE."""
    idade_min = int(cfg["parametros_atuariais"]["idade_minima_ingresso"])
    campos_post = list(campos_posteriores)
    todos_campos = ["DT_ING_SERV_PUB", *campos_post]

    df_out = df.copy()
    for campo in [*todos_campos, col_nasc, col_ente]:
        df_out[campo] = _to_datetime_flex(df_out[campo])

    originais = {campo: df_out[campo].copy() for campo in todos_campos}

    idade_sp = (df_out["DT_ING_SERV_PUB"] - df_out[col_nasc]).dt.days // 365
    mask_sp = (
        df_out["DT_ING_SERV_PUB"].isna()
        | (idade_sp < idade_min)
        | (df_out["DT_ING_SERV_PUB"] > df_out[col_ente])
    )
    df_out.loc[mask_sp, "DT_ING_SERV_PUB"] = df_out.loc[mask_sp, col_ente]

    for campo in campos_post:
        idade_campo = (df_out[campo] - df_out[col_nasc]).dt.days // 365
        mask_campo = (
            df_out[campo].isna()
            | (idade_campo < idade_min)
            | (df_out[campo] < df_out[col_ente])
        )
        df_out.loc[mask_campo, campo] = df_out.loc[mask_campo, col_ente]

    contagens: dict[str, int] = {}
    mask_geral = pd.Series(False, index=df_out.index)
    for campo in todos_campos:
        ambos_nulos = df_out[campo].isna() & originais[campo].isna()
        alterado = (~ambos_nulos) & (
            (df_out[campo] != originais[campo]) | (df_out[campo].isna() != originais[campo].isna())
        )
        contagens[campo] = int(alterado.sum())
        mask_geral = mask_geral | alterado

    return df_out, contagens, mask_geral


def classificar_tipo_fundo(
    df: pd.DataFrame,
    col_nasc: str,
    col_ente: str,
    cfg: dict[str, Any],
    preservar_se_nulo: bool = False,
) -> tuple[pd.DataFrame, dict[Any, int], dict[Any, int], int]:
    """Classifica registros entre FUNPREV (1) e FUNFIN (2) de forma vetorizada."""
    df_out = df.copy()
    df_out[col_ente] = _to_datetime_flex(df_out[col_ente])
    df_out[col_nasc] = _to_datetime_flex(df_out[col_nasc])

    corte_ing = pd.to_datetime(cfg["parametros_atuariais"]["dt_corte_ingresso_fundo"], dayfirst=True)
    corte_nasc = pd.to_datetime(cfg["parametros_atuariais"]["dt_corte_nascimento_fundo"], dayfirst=True)

    tem_fundo_anterior = "CO_TIPO_FUNDO" in df_out.columns
    contagem_antes = df_out["CO_TIPO_FUNDO"].value_counts().to_dict() if tem_fundo_anterior else {}

    if "IN_PREV_COMP" in df_out.columns:
        prev_comp_str = df_out["IN_PREV_COMP"].astype("string").fillna("").str.strip()
        prev_comp_nulo = df_out["IN_PREV_COMP"].isna()
    else:
        prev_comp_str = pd.Series("", index=df_out.index, dtype="string")
        prev_comp_nulo = pd.Series(True, index=df_out.index)

    mask_funfin = (
        (df_out[col_ente] <= corte_ing)
        & (df_out[col_nasc] > corte_nasc)
        & (prev_comp_str == "2")
    )

    novo_fundo = pd.Series(
        np.where(mask_funfin, 2, 1),
        index=df_out.index,
        dtype="Int64",
    )

    if preservar_se_nulo:
        mask_nulo = df_out[col_ente].isna() | df_out[col_nasc].isna() | prev_comp_nulo
        if tem_fundo_anterior:
            fundo_orig = pd.to_numeric(df_out["CO_TIPO_FUNDO"], errors="coerce").astype("Int64")
            novo_fundo = novo_fundo.where(~mask_nulo, fundo_orig)
        else:
            novo_fundo = novo_fundo.where(~mask_nulo, pd.NA)
    else:
        mask_nulo = df_out[col_ente].isna() | df_out[col_nasc].isna()
        novo_fundo = novo_fundo.where(~mask_nulo, pd.NA)

    if tem_fundo_anterior:
        orig_cmp = pd.to_numeric(df_out["CO_TIPO_FUNDO"], errors="coerce").astype("Int64")
        qtd_ajustada = int((orig_cmp.fillna(-1) != novo_fundo.fillna(-1)).sum())
    else:
        qtd_ajustada = len(df_out)

    df_out["CO_TIPO_FUNDO"] = novo_fundo
    contagem_depois = df_out["CO_TIPO_FUNDO"].value_counts().to_dict()
    return df_out, contagem_antes, contagem_depois, qtd_ajustada


def ajustar_poder_por_orgao(
    df: pd.DataFrame,
    cfg: dict[str, Any],
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Ajusta CO_PODER e CO_TIPO_PODER com base em NO_ORGAO conforme configuração."""
    orgaos = cfg["orgaos"]
    cod_poder = orgaos["co_poder"]
    cod_tipo = orgaos["co_tipo_poder"]

    df_out = df.copy()
    df_out["CO_PODER"] = pd.to_numeric(df_out["CO_PODER"], errors="coerce").astype("Int64")
    df_out["CO_TIPO_PODER"] = pd.to_numeric(df_out["CO_TIPO_PODER"], errors="coerce").astype("Int64")

    cond_tcm = df_out["NO_ORGAO"] == orgaos["tcm"]
    cond_camara = df_out["NO_ORGAO"] == orgaos["camara"]
    cond_demais = ~(cond_tcm | cond_camara)

    df_out.loc[cond_tcm, "CO_PODER"] = int(cod_poder["tcm"])
    df_out.loc[cond_camara, "CO_PODER"] = int(cod_poder["camara"])
    df_out.loc[cond_demais, "CO_PODER"] = int(cod_poder["demais"])

    cond_prefeitura = df_out["NO_ORGAO"] == orgaos["prefeitura"]
    cond_tipo_1 = cond_prefeitura | cond_camara | cond_tcm
    cond_tipo_2 = ~cond_tipo_1

    df_out.loc[cond_tipo_1, "CO_TIPO_PODER"] = int(cod_tipo["direta_tipo_1"])
    df_out.loc[cond_tipo_2, "CO_TIPO_PODER"] = int(cod_tipo["indireta_tipo_2"])

    stats = {
        "poder_tcm": int(cond_tcm.sum()),
        "poder_camara": int(cond_camara.sum()),
        "poder_demais": int(cond_demais.sum()),
        "tipo_1": int(cond_tipo_1.sum()),
        "tipo_2": int(cond_tipo_2.sum()),
    }
    return df_out, stats


def validar_base_final(
    df: pd.DataFrame,
    massa: str,
    cfg: dict[str, Any],
) -> dict[str, Any]:
    """Executa validação estrutural e de consistência sobre a base gold de uma massa."""
    regras = cfg["validacao"][massa]
    colunas = df.columns.tolist()
    obrigatorias = regras["colunas_obrigatorias"]
    nao_nulas = regras["colunas_nao_nulas"]
    chaves = regras.get("colunas_chave", [])

    erros: list[str] = []
    avisos: list[str] = []

    total_registros = len(df)
    if total_registros == 0:
        erros.append("Base final vazia (0 registros).")

    colunas_faltando = [c for c in obrigatorias if c not in colunas]
    if colunas_faltando:
        erros.append(f"Colunas obrigatórias ausentes: {colunas_faltando}")

    nulos_criticos: dict[str, int] = {}
    for col in nao_nulas:
        if col in df.columns:
            qtd_nulos = int(df[col].isna().sum())
            if qtd_nulos > 0:
                nulos_criticos[col] = qtd_nulos
                erros.append(f"Coluna crítica '{col}' possui {qtd_nulos} valores nulos.")

    duplicados_linha = int(df.duplicated().sum())
    if duplicados_linha > 0:
        avisos.append(f"Registros inteiramente duplicados: {duplicados_linha}")

    duplicados_chave = 0
    if chaves and all(c in df.columns for c in chaves):
        duplicados_chave = int(df.duplicated(subset=chaves).sum())
        if duplicados_chave > 0:
            avisos.append(f"Chave {chaves} repetida em {duplicados_chave} linhas (múltiplos vínculos ou duplicidade).")

    sal_min = float(cfg["parametros_financeiros"]["salario_minimo"])
    tol = float(cfg["parametros_financeiros"]["tolerancia_financeira"])

    if massa == "servidor" and "VL_BASE_CALCULO" in df.columns and "VL_REMUNERACAO" in df.columns:
        base_num = pd.to_numeric(df["VL_BASE_CALCULO"], errors="coerce")
        remu_num = pd.to_numeric(df["VL_REMUNERACAO"], errors="coerce")
        abaixo_piso = int(((base_num < sal_min - tol) | (remu_num < sal_min - tol)).sum())
        if abaixo_piso > 0:
            erros.append(f"Encontrados {abaixo_piso} servidores com base ou remuneração abaixo do salário mínimo.")

        base_maior_remu = int((base_num > remu_num + tol).sum())
        if base_maior_remu > 0:
            avisos.append(
                f"Registros com VL_BASE_CALCULO > VL_REMUNERACAO (composição de folha): {base_maior_remu}."
            )

        if "VL_CONTRIBUICAO" in df.columns:
            contrib_num = pd.to_numeric(df["VL_CONTRIBUICAO"], errors="coerce")
            contrib_zero_piso = int(
                (((base_num - sal_min).abs() <= tol) & (contrib_num <= tol)).sum()
            )
            if contrib_zero_piso > 0:
                erros.append(
                    f"Encontrados {contrib_zero_piso} servidores com base igual ao salário mínimo e contribuição zerada."
                )

            contrib_maior_remu = int((contrib_num > remu_num + tol).sum())
            if contrib_maior_remu > 0:
                erros.append(
                    f"Encontrados {contrib_maior_remu} servidores com contribuição superior à remuneração."
                )

    if massa == "aposentados" and "VL_APOSENTADORIA" in df.columns:
        apos_num = pd.to_numeric(df["VL_APOSENTADORIA"], errors="coerce")
        abaixo_piso = int((apos_num < sal_min - tol).sum())
        if abaixo_piso > 0:
            erros.append(f"Encontrados {abaixo_piso} aposentados com benefício abaixo do salário mínimo.")

    if massa == "pensionistas" and "VL_PCT_QUOTA" in df.columns and "ID_INSTITUIDOR_MATRICULA" in df.columns:
        quotas = pd.to_numeric(df["VL_PCT_QUOTA"], errors="coerce")
        soma_quotas = quotas.groupby(df["ID_INSTITUIDOR_MATRICULA"]).sum()
        quotas_invalidas = int(((soma_quotas - 100.0).abs() > 0.05).sum())
        if quotas_invalidas > 0:
            erros.append(f"Encontrados {quotas_invalidas} instituidores cuja soma de cotas difere de 100%.")

        if "VL_BENEF_PENSAO" in df.columns and "VL_TOT_PENSAO" in df.columns:
            benef = pd.to_numeric(df["VL_BENEF_PENSAO"], errors="coerce")
            tot = pd.to_numeric(df["VL_TOT_PENSAO"], errors="coerce")
            quota_esp = np.where(tot > 0, (benef / tot) * 100.0, 0.0)
            cotas_incompativeis = int(((quotas - quota_esp).abs() > 0.05).sum())
            if cotas_incompativeis > 0:
                erros.append(
                    f"Encontrados {cotas_incompativeis} pensionistas com VL_PCT_QUOTA incompatível com VL_BENEF_PENSAO/VL_TOT_PENSAO."
                )

    return {
        "ok": len(erros) == 0,
        "massa": massa,
        "total_registros": total_registros,
        "total_colunas": len(colunas),
        "colunas_faltando": colunas_faltando,
        "nulos_criticos": nulos_criticos,
        "duplicados_linha": duplicados_linha,
        "duplicados_chave": duplicados_chave,
        "total_celulas_nulas": int(df.isna().sum().sum()),
        "erros": erros,
        "avisos": avisos,
    }


def imprimir_relatorio_validacao(relatorio: dict[str, Any], arquivo_nome: str) -> None:
    """Imprime relatório padronizado da validação final da camada gold."""
    print(f"\n🔍 Validação do arquivo {arquivo_nome}")
    print("----------------------------------------")
    print(f"✅ Total de registros: {relatorio['total_registros']}")
    print(f"📊 Total de colunas: {relatorio['total_colunas']}")
    print(f"⚠️ Registros inteiramente duplicados: {relatorio['duplicados_linha']}")
    print(f"⚠️ Chaves repetidas: {relatorio['duplicados_chave']}")
    print(f"❗ Células nulas (total): {relatorio['total_celulas_nulas']}")

    for aviso in relatorio["avisos"]:
        print(f"⚠️ Aviso: {aviso}")

    if relatorio["erros"]:
        for erro in relatorio["erros"]:
            print(f"🚨 Erro: {erro}")
    else:
        print("✅ Todas as validações estruturais e de consistência passaram.")

