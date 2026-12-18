import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]


class TestPipelinesE2E(unittest.TestCase):
    def _run_integrator(self, script_rel: str, workspace: Path) -> subprocess.CompletedProcess:
        env = os.environ.copy()
        env["PIPELINE_ROOT"] = str(workspace)
        env["PIPELINE_CONFIG"] = str(PROJECT_ROOT / "config" / "pipeline_config.json")
        env["PYTHONIOENCODING"] = "utf-8"
        return subprocess.run(
            [sys.executable, str(PROJECT_ROOT / script_rel)],
            cwd=str(PROJECT_ROOT),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )

    def test_pipeline_servidor_e2e(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / ".raw").mkdir(parents=True)
            df_raw = pd.DataFrame(
                [
                    {
                        "ID_SERVIDOR_MATRICULA": "1",
                        "ID_SERVIDOR_CPF": "11111111111",
                        "DT_NASC_SERVIDOR": "1985-01-10",
                        "DT_ING_ENTE": "2010-05-01",
                        "DT_ING_SERV_PUB": "2012-01-01",
                        "DT_ING_CARREIRA": "2008-01-01",
                        "DT_ING_CARGO": None,
                        "IN_PREV_COMP": "2",
                        "CO_TIPO_FUNDO": 1,
                        "NO_CARREIRA": "ANALISTA",
                        "NO_ORGAO": "PREFEITURA DO MUNICIPIO DE SAO PAULO",
                        "CO_PODER": 9,
                        "CO_TIPO_PODER": 9,
                        "CO_CRITERIO_ELEGIBILIDADE": None,
                        "CO_TIPO_VINCULO": 1,
                        "VL_BASE_CALCULO": 5000.0,
                        "VL_REMUNERACAO": 5000.0,
                        "VL_CONTRIBUICAO": None,
                        "VL_TETO_ESPECIFICO": 40824.10,
                        "NU_TEMPO_RGPS": 30000,
                    },
                    {
                        "ID_SERVIDOR_MATRICULA": "3",
                        "ID_SERVIDOR_CPF": "33333333333",
                        "DT_NASC_SERVIDOR": "1982-04-12",
                        "DT_ING_ENTE": "2015-03-01",
                        "DT_ING_SERV_PUB": "2015-03-01",
                        "DT_ING_CARREIRA": "2015-03-01",
                        "DT_ING_CARGO": "2015-03-01",
                        "IN_PREV_COMP": "2",
                        "CO_TIPO_FUNDO": 1,
                        "NO_CARREIRA": "ANALISTA",
                        "NO_ORGAO": "PREFEITURA DO MUNICIPIO DE SAO PAULO",
                        "CO_PODER": 1,
                        "CO_TIPO_PODER": 1,
                        "CO_CRITERIO_ELEGIBILIDADE": 1,
                        "CO_TIPO_VINCULO": 1,
                        "VL_BASE_CALCULO": 1621.0,
                        "VL_REMUNERACAO": 1621.0,
                        "VL_CONTRIBUICAO": 0.0,
                        "VL_TETO_ESPECIFICO": 40824.10,
                        "NU_TEMPO_RGPS": 100,
                    },
                    {
                        "ID_SERVIDOR_MATRICULA": "4",
                        "ID_SERVIDOR_CPF": "44444444444",
                        "DT_NASC_SERVIDOR": "1978-08-20",
                        "DT_ING_ENTE": "2010-01-01",
                        "DT_ING_SERV_PUB": "2010-01-01",
                        "DT_ING_CARREIRA": "2010-01-01",
                        "DT_ING_CARGO": "2010-01-01",
                        "IN_PREV_COMP": "2",
                        "CO_TIPO_FUNDO": 1,
                        "NO_CARREIRA": "PROCURADOR",
                        "NO_ORGAO": "PREFEITURA DO MUNICIPIO DE SAO PAULO",
                        "CO_PODER": 1,
                        "CO_TIPO_PODER": 1,
                        "CO_CRITERIO_ELEGIBILIDADE": 1,
                        "CO_TIPO_VINCULO": 1,
                        "VL_BASE_CALCULO": 46366.19,
                        "VL_REMUNERACAO": 55217.18,
                        "VL_CONTRIBUICAO": 6491.26,
                        "VL_TETO_ESPECIFICO": 46366.19,
                        "NU_TEMPO_RGPS": 200,
                    },
                    {
                        "ID_SERVIDOR_MATRICULA": "2",
                        "ID_SERVIDOR_CPF": "22222222222",
                        "DT_NASC_SERVIDOR": "1990-02-20",
                        "DT_ING_ENTE": "2020-01-01",
                        "DT_ING_SERV_PUB": "2020-01-01",
                        "DT_ING_CARREIRA": "2020-01-01",
                        "DT_ING_CARGO": "2020-01-01",
                        "IN_PREV_COMP": "1",
                        "CO_TIPO_FUNDO": 1,
                        "NO_CARREIRA": "ANALISTA",
                        "NO_ORGAO": "IPREM",
                        "CO_PODER": 1,
                        "CO_TIPO_PODER": 1,
                        "CO_CRITERIO_ELEGIBILIDADE": 1,
                        "CO_TIPO_VINCULO": 4,
                        "VL_BASE_CALCULO": None,
                        "VL_REMUNERACAO": 4000.0,
                        "VL_CONTRIBUICAO": None,
                        "VL_TETO_ESPECIFICO": 40824.10,
                        "NU_TEMPO_RGPS": 100,
                    },
                ]
            )
            df_raw.to_excel(ws / ".raw" / "servidores_teste.xlsx", index=False)

            res = self._run_integrator("scripts/integrator_servidor.py", ws)
            self.assertEqual(res.returncode, 0, msg=res.stdout + "\n" + res.stderr)

            df_gold = pd.read_excel(ws / "gold" / "servidor_final.xlsx")
            df_comiss = pd.read_excel(ws / "gold" / "servidor_cargo_comissao.xlsx")
            self.assertEqual(len(df_comiss), 1)
            self.assertEqual(len(df_gold), 3)
            by_id = df_gold.set_index(df_gold["ID_SERVIDOR_MATRICULA"].astype(str))
            self.assertEqual(int(by_id.loc["1", "CO_TIPO_FUNDO"]), 2)
            self.assertAlmostEqual(float(by_id.loc["1", "VL_CONTRIBUICAO"]), 700.0, places=2)
            self.assertEqual(int(by_id.loc["1", "NU_TEMPO_RGPS"]), 22280)
            # Regra art. 23: base 1621 contribui 14% (226.94), nunca 0
            self.assertAlmostEqual(float(by_id.loc["3", "VL_CONTRIBUICAO"]), 226.94, places=2)
            # Remuneração > teto é limitada ao teto (46366.19), não ao salário mínimo
            self.assertAlmostEqual(float(by_id.loc["4", "VL_REMUNERACAO"]), 46366.19, places=2)
            self.assertAlmostEqual(float(by_id.loc["4", "VL_BASE_CALCULO"]), 46366.19, places=2)
            self.assertTrue((ws / "logs" / "integrador_servidor.log").exists())

    def test_pipeline_aposentados_e2e(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / ".raw").mkdir(parents=True)
            df_raw = pd.DataFrame(
                [
                    {
                        "ID_APOSENTADO_MATRICULA": "10",
                        "ID_APOSENTADO_CPF": "33333333333",
                        "DT_NASC_APOSENTADO": "1965-05-01",
                        "DT_ING_ENTE": "2010-01-01",
                        "DT_ING_SERV_PUB": "2010-01-01",
                        "IN_PREV_COMP": "2",
                        "CO_TIPO_FUNDO": 1,
                        "NO_ORGAO": "TRIBUNAL DE CONTAS DO MUNICIPIO DE SAO PAULO",
                        "CO_PODER": 1,
                        "CO_TIPO_PODER": 2,
                        "CO_CONDICAO_APOSENTADO": 2,
                        "CO_TIPO_APOSENTADORIA": None,
                        "CO_EST_CIVIL_APOSENTADO": None,
                        "VL_APOSENTADORIA": 2621.0,
                        "VL_CONTRIBUICAO": 0.0,
                        "VL_TETO_ESPECIFICO": 40824.10,
                    }
                ]
            )
            df_raw.to_excel(ws / ".raw" / "aposentados_teste.xlsx", index=False)

            res = self._run_integrator("scripts/integrator_aposentados.py", ws)
            self.assertEqual(res.returncode, 0, msg=res.stdout + "\n" + res.stderr)

            df_gold = pd.read_excel(ws / "gold" / "aposentados_final.xlsx")
            self.assertEqual(int(df_gold.loc[0, "CO_PODER"]), 5)
            self.assertEqual(int(df_gold.loc[0, "CO_TIPO_PODER"]), 1)
            self.assertEqual(int(df_gold.loc[0, "CO_TIPO_APOSENTADORIA"]), 4)
            self.assertEqual(int(df_gold.loc[0, "CO_EST_CIVIL_APOSENTADO"]), 1)
            self.assertAlmostEqual(float(df_gold.loc[0, "VL_CONTRIBUICAO"]), 140.0, places=2)

    def test_pipeline_pensionistas_e2e(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / ".raw").mkdir(parents=True)
            df_raw = pd.DataFrame(
                [
                    {
                        "ID_INSTITUIDOR_MATRICULA": "900",
                        "ID_PENSIONISTA_MATRICULA": "901",
                        "DT_NASC_INSTITUIDOR": "1950-01-01",
                        "DT_NASC_PENSIONISTA": "2010-01-01",
                        "DT_INICIO_PENSAO": "2008-01-01",
                        "CO_TIPO_FUNDO": 2,
                        "CO_PODER": 1,
                        "CO_TIPO_RELACAO": None,
                        "VL_TETO_ESPECIFICO": None,
                        "VL_BENEF_PENSAO": 1000.0,
                        "VL_TOT_PENSAO": 1000.0,
                        "VL_PCT_QUOTA": None,
                        "VL_CONTRIBUICAO": None,
                    },
                    {
                        "ID_INSTITUIDOR_MATRICULA": "950",
                        "ID_PENSIONISTA_MATRICULA": "951",
                        "DT_NASC_INSTITUIDOR": "1960-01-01",
                        "DT_NASC_PENSIONISTA": "1985-01-01",
                        "DT_INICIO_PENSAO": "2020-01-01",
                        "CO_TIPO_FUNDO": 2,
                        "CO_PODER": 1,
                        "CO_TIPO_RELACAO": 1,
                        "VL_TETO_ESPECIFICO": 40824.10,
                        "VL_BENEF_PENSAO": 2411.33,
                        "VL_TOT_PENSAO": 4822.66,
                        "VL_PCT_QUOTA": 50.0,
                        "VL_CONTRIBUICAO": 224.11,
                    },
                    {
                        "ID_INSTITUIDOR_MATRICULA": "950",
                        "ID_PENSIONISTA_MATRICULA": "952",
                        "DT_NASC_INSTITUIDOR": "1960-01-01",
                        "DT_NASC_PENSIONISTA": "1987-01-01",
                        "DT_INICIO_PENSAO": "2020-01-01",
                        "CO_TIPO_FUNDO": 2,
                        "CO_PODER": 1,
                        "CO_TIPO_RELACAO": 1,
                        "VL_TETO_ESPECIFICO": 40824.10,
                        "VL_BENEF_PENSAO": 3769.81,
                        "VL_TOT_PENSAO": 7539.62,
                        "VL_PCT_QUOTA": 50.0,
                        "VL_CONTRIBUICAO": 414.30,
                    },
                ]
            )
            df_raw.to_excel(ws / ".raw" / "pensionistas_teste.xlsx", index=False)

            res = self._run_integrator("scripts/integrator_pensionistas.py", ws)
            self.assertEqual(res.returncode, 0, msg=res.stdout + "\n" + res.stderr)

            df_gold = pd.read_excel(ws / "gold" / "pensionistas_final.xlsx")
            by_pens = df_gold.set_index(df_gold["ID_PENSIONISTA_MATRICULA"].astype(str))
            self.assertEqual(int(by_pens.loc["901", "CO_TIPO_FUNDO"]), 1)
            self.assertAlmostEqual(float(by_pens.loc["901", "VL_TOT_PENSAO"]), 1621.0, places=2)
            self.assertAlmostEqual(float(by_pens.loc["901", "VL_PCT_QUOTA"]), 100.0, places=2)
            self.assertAlmostEqual(float(by_pens.loc["901", "VL_CONTRIBUICAO"]), 0.0, places=2)
            self.assertEqual(int(by_pens.loc["901", "CO_TIPO_RELACAO"]), 6)
            self.assertEqual(int(by_pens.loc["901", "CO_DURACAO"]), 2)
            self.assertEqual(int(by_pens.loc["901", "NU_TEMPO_DURACAO"]), 5)
            # Instituidor 950: cotas originais preservadas (Dec. 61.150/2022, Art. 40, § 2º)
            self.assertAlmostEqual(float(by_pens.loc["951", "VL_PCT_QUOTA"]), 50.0, places=2)
            self.assertAlmostEqual(float(by_pens.loc["952", "VL_PCT_QUOTA"]), 50.0, places=2)


if __name__ == "__main__":
    unittest.main()

