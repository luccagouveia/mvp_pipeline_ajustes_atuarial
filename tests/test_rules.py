import sys
import unittest
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = PROJECT_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from common import (
    ajustar_dt_ing_ente,
    ajustar_dt_ing_serv_pub,
    ajustar_poder_por_orgao,
    classificar_tipo_fundo,
    load_config,
    resolver_coluna_ingresso,
    validar_base_final,
)


class TestSharedRules(unittest.TestCase):
    def setUp(self) -> None:
        self.cfg = load_config()

    def test_resolver_coluna_ingresso(self) -> None:
        df1 = pd.DataFrame({"DT_ING_ENTE": ["2020-01-01"]})
        df2 = pd.DataFrame({"DATA DE INGRESSO NO ENTE": ["2020-01-01"]})
        df3 = pd.DataFrame({"OUTRA": [1]})

        self.assertEqual(resolver_coluna_ingresso(df1), "DT_ING_ENTE")
        self.assertEqual(resolver_coluna_ingresso(df2), "DATA DE INGRESSO NO ENTE")
        with self.assertRaises(KeyError):
            resolver_coluna_ingresso(df3)

    def test_ajustar_dt_ing_ente_recalcula_nulo_e_menor_18_e_limita_teto(self) -> None:
        df = pd.DataFrame(
            {
                "DT_NASC_SERVIDOR": ["1990-01-01", "2005-06-01", "1980-03-15"],
                "DT_ING_ENTE": [None, "2018-01-01", "2010-05-01"],
            }
        )
        df_out, mask, col = ajustar_dt_ing_ente(df, "DT_NASC_SERVIDOR", self.cfg)
        self.assertEqual(col, "DT_ING_ENTE")
        self.assertEqual(mask.tolist(), [True, True, False])
        self.assertEqual(df_out.loc[0, "DT_ING_ENTE"], pd.Timestamp("2015-01-01"))
        self.assertEqual(df_out.loc[1, "DT_ING_ENTE"], pd.Timestamp("2024-12-31"))
        self.assertEqual(df_out.loc[2, "DT_ING_ENTE"], pd.Timestamp("2010-05-01"))

    def test_ajustar_dt_ing_serv_pub_hierarquia(self) -> None:
        df = pd.DataFrame(
            {
                "DT_NASC_SERVIDOR": ["1985-01-01", "1985-01-01"],
                "DT_ING_ENTE": ["2015-01-01", "2015-01-01"],
                "DT_ING_SERV_PUB": ["2018-01-01", "2010-01-01"],
                "DT_ING_CARREIRA": ["2012-01-01", "2016-01-01"],
                "DT_ING_CARGO": [None, "2016-01-01"],
            }
        )
        df_out, contagens, mask_geral = ajustar_dt_ing_serv_pub(
            df,
            col_nasc="DT_NASC_SERVIDOR",
            col_ente="DT_ING_ENTE",
            campos_posteriores=["DT_ING_CARREIRA", "DT_ING_CARGO"],
            cfg=self.cfg,
        )
        self.assertEqual(contagens["DT_ING_SERV_PUB"], 1)
        self.assertEqual(contagens["DT_ING_CARREIRA"], 1)
        self.assertEqual(contagens["DT_ING_CARGO"], 1)
        self.assertTrue(mask_geral.loc[0])
        self.assertFalse(mask_geral.loc[1])
        self.assertEqual(df_out.loc[0, "DT_ING_SERV_PUB"], pd.Timestamp("2015-01-01"))
        self.assertEqual(df_out.loc[0, "DT_ING_CARREIRA"], pd.Timestamp("2015-01-01"))
        self.assertEqual(df_out.loc[0, "DT_ING_CARGO"], pd.Timestamp("2015-01-01"))

    def test_classificar_tipo_fundo_regras_decretos(self) -> None:
        df = pd.DataFrame(
            {
                "DT_ING_ENTE": ["2018-12-27", "2018-12-28", "2010-01-01", "2010-01-01", None],
                "DT_NASC_SERVIDOR": ["1970-01-01", "1970-01-01", "1957-02-28", "1970-01-01", "1970-01-01"],
                "IN_PREV_COMP": ["2", "2", "2", "1", "2"],
                "CO_TIPO_FUNDO": [1, 2, 2, 2, 2],
            }
        )
        df_out, _, _, _ = classificar_tipo_fundo(
            df, "DT_NASC_SERVIDOR", "DT_ING_ENTE", self.cfg, preservar_se_nulo=False
        )
        self.assertEqual(df_out.loc[0, "CO_TIPO_FUNDO"], 2)  # FUNFIN
        self.assertEqual(df_out.loc[1, "CO_TIPO_FUNDO"], 1)  # ingresso > 27/12/2018 -> FUNPREV
        self.assertEqual(df_out.loc[2, "CO_TIPO_FUNDO"], 1)  # nasc <= 28/02/1957 -> FUNPREV
        self.assertEqual(df_out.loc[3, "CO_TIPO_FUNDO"], 1)  # aderiu RPC -> FUNPREV
        self.assertTrue(pd.isna(df_out.loc[4, "CO_TIPO_FUNDO"]))

        df_pres, _, _, _ = classificar_tipo_fundo(
            df, "DT_NASC_SERVIDOR", "DT_ING_ENTE", self.cfg, preservar_se_nulo=True
        )
        self.assertEqual(df_pres.loc[4, "CO_TIPO_FUNDO"], 2)

    def test_ajustar_poder_por_orgao(self) -> None:
        df = pd.DataFrame(
            {
                "NO_ORGAO": [
                    "TRIBUNAL DE CONTAS DO MUNICIPIO DE SAO PAULO",
                    "Câmara Municipal de São Paulo",
                    "PREFEITURA DO MUNICIPIO DE SAO PAULO",
                    "IPREM - AUTARQUIA",
                ],
                "CO_PODER": [None, None, None, None],
                "CO_TIPO_PODER": [None, None, None, None],
            }
        )
        df_out, stats = ajustar_poder_por_orgao(df, self.cfg)
        self.assertEqual(df_out["CO_PODER"].tolist(), [5, 2, 1, 1])
        self.assertEqual(df_out["CO_TIPO_PODER"].tolist(), [1, 1, 1, 2])
        self.assertEqual(stats["tipo_1"], 3)
        self.assertEqual(stats["tipo_2"], 1)

    def test_validar_base_final_detecta_erros_e_sucesso(self) -> None:
        df_ok = pd.DataFrame(
            {
                "ID_SERVIDOR_MATRICULA": ["1001"],
                "ID_SERVIDOR_CPF": ["12345678900"],
                "DT_NASC_SERVIDOR": ["1980-01-01"],
                "DT_ING_ENTE": ["2010-01-01"],
                "CO_TIPO_FUNDO": [2],
                "CO_PODER": [1],
                "CO_TIPO_PODER": [1],
                "VL_BASE_CALCULO": [3000.0],
                "VL_REMUNERACAO": [3000.0],
                "VL_CONTRIBUICAO": [420.0],
            }
        )
        res_ok = validar_base_final(df_ok, "servidor", self.cfg)
        self.assertTrue(res_ok["ok"])

        df_bad = df_ok.copy()
        df_bad.loc[0, "VL_BASE_CALCULO"] = 1000.0
        res_bad = validar_base_final(df_bad, "servidor", self.cfg)
        self.assertFalse(res_bad["ok"])
        self.assertTrue(any("abaixo do salário mínimo" in e for e in res_bad["erros"]))

        df_zero = df_ok.copy()
        df_zero.loc[0, "VL_BASE_CALCULO"] = 1621.0
        df_zero.loc[0, "VL_REMUNERACAO"] = 1621.0
        df_zero.loc[0, "VL_CONTRIBUICAO"] = 0.0
        res_zero = validar_base_final(df_zero, "servidor", self.cfg)
        self.assertFalse(res_zero["ok"])
        self.assertTrue(any("contribuição zerada" in e for e in res_zero["erros"]))

        df_pens_ok_parcial = pd.DataFrame(
            {
                "ID_INSTITUIDOR_MATRICULA": ["10"],
                "ID_PENSIONISTA_MATRICULA": ["101"],
                "DT_NASC_PENSIONISTA": ["1970-01-01"],
                "CO_TIPO_FUNDO": list((1,)),
                "CO_TIPO_RELACAO": list((1,)),
                "CO_CONDICAO": list((1,)),
                "CO_DURACAO": list((1,)),
                "NU_TEMPO_DURACAO": list((0,)),
                "VL_BENEF_PENSAO": [2411.33],
                "VL_TOT_PENSAO": [2411.33],
                "VL_PCT_QUOTA": [60.0],
                "VL_CONTRIBUICAO": [319.21],
            }
        )
        res_pens_ok = validar_base_final(df_pens_ok_parcial, "pensionistas", self.cfg)
        self.assertTrue(res_pens_ok["ok"])

        df_pens_bad = pd.DataFrame(
            {
                "ID_INSTITUIDOR_MATRICULA": ["10", "10"],
                "ID_PENSIONISTA_MATRICULA": ["101", "102"],
                "DT_NASC_PENSIONISTA": ["1970-01-01", "1975-01-01"],
                "CO_TIPO_FUNDO": list((1, 1)),
                "CO_TIPO_RELACAO": list((1, 1)),
                "CO_CONDICAO": list((1, 1)),
                "CO_DURACAO": list((1, 1)),
                "NU_TEMPO_DURACAO": list((0, 0)),
                "VL_BENEF_PENSAO": [2411.33, 3769.81],
                "VL_TOT_PENSAO": [6181.14, 6181.14],
                "VL_PCT_QUOTA": [60.0, 50.0],
                "VL_CONTRIBUICAO": [319.21, 319.21],
            }
        )
        res_pens_bad = validar_base_final(df_pens_bad, "pensionistas", self.cfg)
        self.assertFalse(res_pens_bad["ok"])
        self.assertTrue(any("excede 100%" in e for e in res_pens_bad["erros"]))


if __name__ == "__main__":
    unittest.main()

