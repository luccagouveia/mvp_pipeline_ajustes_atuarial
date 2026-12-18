# 📊 Pipeline_ajustes_atuarial

Projeto voltado para o **tratamento, ajuste e qualificação de bases atuariais do RPPS do Município de São Paulo**, com foco nas massas de:

- Servidores Ativos  
- Aposentados  
- Pensionistas  

O pipeline atua diretamente sobre as bases previdenciárias, aplicando de forma estruturada:

- Regras de consistência e validação de dados  
- Correções estruturais e financeiras  
- Verificação de dependência entre campos  
- Aplicação de regras legais e atuariais (com destaque para contribuições previdenciárias)  

Cada etapa do processamento é isolada e auditável, garantindo:

- Rastreabilidade completa  
- Reprodutibilidade dos dados  
- Confiabilidade no resultado final  

O fluxo foi projetado para suportar tratamento automatizado com alta aderência às normas previdenciárias vigentes, reduzindo inconsistências e preparando as bases para análise atuarial.

## 🗂️ Estrutura de Diretórios

pipeline_ajustes_atuarial/  
├── .raw/  
│   └── Dados originais de entrada (arquivos .xlsx)  
│  
├── .silver/  
│   └── Camada intermediária com dados tratados em formato Parquet  
│   ├── .silver_aposentados/  
│   ├── .silver_pensionistas/  
│   └── .silver_servidor/  
│  
├── gold/  
│   └── Camada de saída com dados finais prontos para consumo (arquivos .xlsx)  
│  
├── config/  
│   └── pipeline_config.json (parâmetros legais, financeiros, órgãos e esquemas de validação)  
│  
├── logs/  
│   └── Logs de execução, auditoria e rastreabilidade do pipeline  
│  
├── scripts/  
│   ├── common/ (config, io, rules e runner compartilhados)  
│   ├── run_pipeline.py (orquestrador geral)  
│   ├── integrator_aposentados.py  
│   ├── integrator_pensionistas.py  
│   ├── integrator_servidor.py  
│   ├── scripts_aposentados/  
│   ├── scripts_pensionistas/  
│   └── scripts_servidor/  
│  
├── tests/  
│   └── Testes unitários e de integração ponta a ponta (unittest)  
│  
├── venv/  
│   └── Ambiente virtual Python (isolamento de dependências)  
│  
├── README.md  
│   └── Documentação do projeto  
│  
├── requirements.txt  
│   └── Lista de dependências da aplicação  


## 🚀 Instruções Básicas de Uso

### 📁 Preparação
    Coloque os arquivos .xlsx originais na pasta .raw, seguindo o padrão de nome:

    servidor_AAAA_MM.xlsx
    aposentados_AAAA_MM.xlsx
    pensionistas_AAAA_MM.xlsx

    Certifique-se de que o ambiente virtual está ativado e os pacotes do requirements.txt estão instalados corretamente.
    
    Os dados ajustados serão salvos em:
    .silver (formato Parquet) para registros intermediários
    .gold (formato Excel) para os resultados finais

    Os logs de execução são registrados em:
        logs/integrador_pensionistas.log
        logs/integrador_aposentados.log
        logs/integrador_servidor.log

### 🚀 Execução
    Execute o orquestrador geral ou cada massa individualmente usando o Python da venv:
        .\venv\Scripts\python.exe scripts/run_pipeline.py
        .\venv\Scripts\python.exe scripts/run_pipeline.py --massa servidor aposentados

    Ou individualmente:
        .\venv\Scripts\python.exe scripts/integrator_servidor.py  
        .\venv\Scripts\python.exe scripts/integrator_aposentados.py  
        .\venv\Scripts\python.exe scripts/integrator_pensionistas.py

    Para rodar a suíte de testes:
        .\venv\Scripts\python.exe -m unittest discover -s tests -v

### ⚙️ Tecnologias Utilizadas

- Python 3.10+ (recomendado 3.11+)
- Pandas (manipulação e transformação de dados)
- PyArrow (leitura e escrita de arquivos Parquet)
- OpenPyXL (leitura e escrita de arquivos Excel)
- Loguru (registro e monitoramento de logs)
- Subprocess (orquestração e execução dos scripts do pipeline)
- Visual Studio Code (ambiente de desenvolvimento)

### 📌 Observações

Os arquivos devem seguir o padrão de nome:
servidor_AAAA_MM.xlsx
aposentados_AAAA_MM.xlsx
pensionistas_AAAA_MM.xlsx

O pipeline utiliza `config/pipeline_config.json` para centralizar parâmetros de competência, limites financeiros e regras de órgãos, e `scripts/run_pipeline.py` para execução consolidada das três massas.


## 📋 Regras de Negócio Aplicadas

### 🔄 Dependências entre Campos

As regras de tratamento consideram relações lógicas entre campos, garantindo consistência técnica e aderência aos critérios legais e atuariais:

- **CO_TIPO_FUNDO:** Classificação entre FUNPREV (1) e FUNFIN (2), conforme os Decretos Municipais nº 61.151/2022 e nº 64.144/2025:
  - **FUNFIN (2):**  
    - DT_ING_ENTE ≤ 27/12/2018  
    - DT_NASC_SERVIDOR > 28/02/1957  
    - IN_PREV_COMP = "2"
  - **FUNPREV (1):**  
    - Demais casos  
    - Incluindo IN_PREV_COMP = "1"

---

- **Hierarquia de datas de ingresso:**
  - DT_ING_SERV_PUB, DT_ING_CARGO e DT_ING_CARREIRA devem respeitar a data de ingresso no ente (DT_ING_ENTE)
  - DT_ING_ENTE deve ser coerente com a data de nascimento do servidor (DT_NASC_SERVIDOR)

---

- **Dependências financeiras:**
  - VL_CONTRIBUICAO é calculado com base na remuneração/benefício e nas regras legais vigentes
  - Para pensionistas:
    - Incide apenas sobre o valor que excede o salário mínimo
    - É proporcional à quota (VL_PCT_QUOTA)
  
---

- **Limites atuariais:**
  - NU_TEMPO_RGPS limitado ao teto atuarial de **22.280 meses**

---

- **Consistência de dados:**
  - Campos dependentes são recalculados quando inconsistentes
  - Valores nulos ou inválidos são tratados conforme regra de negócio
  - Ajustes são aplicados de forma controlada, evitando sobrescrita indevida de dados válidos

## ⚠️ Gatilhos de Inconsistência

Os ajustes são aplicados somente em registros que apresentarem inconsistência.
As validações são realizadas por funções específicas que detectam anomalias antes de aplicar qualquer transformação.
Registros válidos seguem diretamente para .gold; registros inconsistentes passam por .silver.

## 🧾 Regras Específicas por Tipo de Base

### 🧑‍💼 Servidores Ativos
- CO_TIPO_FUNDO: Registros com código 9 são tratados como servidores cedidos.
- CO_TIPO_PODER: Ajustado para 1 (Administração Direta) quando CO_PODER ≠ 1.
- CO_CRITERIO_ELEGIBILIDADE: Preenchido com 1 (Sem Critério Diferenciado) quando ausente.
- DT_ING_ENTE: Ajustado para garantir idade mínima de ingresso compatível com regras atuariais.
- DT_ING_SERV_PUB, DT_ING_CARREIRA, DT_ING_CARGO: Preenchidos com base em DT_ING_ENTE quando ausentes.
- VL_BASE_CALCULO e VL_REMUNERACAO:
    - Imputados pela média saneada por carreira (NO_CARREIRA) quando nulos ou fora dos limites, respeitando o piso de R$ 1.621,00 e o teto (VL_TETO_ESPECIFICO).
- VL_CONTRIBUICAO:
    - Calculado como 14% sobre a totalidade de `VL_BASE_CALCULO` (art. 23 do Decreto Municipal nº 61.151/2022), sem isenção de salário mínimo.
- NU_TEMPO_RGPS:
    - Limitado ao teto atuarial de 22.280 meses.

---

### 🧓 Servidores Aposentados
- CO_TIPO_PODER:
    - Ajustado para 1 (Administração Direta) quando CO_PODER ≠ 1.

- CO_TIPO_APOSENTADORIA:
    - Padronizado para valores inteiros (ex.: 1, 2, 3...).
    - Classificado conforme tipo de benefício (ex.: tempo de contribuição, invalidez).

- DT_ING_ENTE e DT_ING_SERV_PUB:
    - Ajustados para garantir coerência com a idade do servidor.

- VL_APOSENTADORIA:
    - Corrigido para respeitar o salário mínimo vigente e limites legais.

- VL_CONTRIBUICAO:
    - Calculado conforme legislação:
        - Incide apenas sobre o valor que excede o salário mínimo.
        - Aplicação da alíquota de 14% sobre o excedente.
    - Valores nulos ou inconsistentes são recalculados.

---

### 👨‍👧 Pensionistas
- CO_TIPO_RELACAO:
    - Preenchido com valor padrão (6 - Outros) quando ausente.

- VL_TOT_PENSAO:
    - Preenchido quando ausente (assumindo o valor integral do benefício quando `VL_PCT_QUOTA` também estiver vazio, ou calculado pela proporção quando a cota existir).
    - Saneado pela soma dos benefícios apenas nos vínculos (`ID_PENSAO+VINC_PENSAO`) cuja soma das cotas exceder 100%.

- VL_PCT_QUOTA:
    - Cotas originais preservadas sem redistribuição entre dependentes remanescentes (§ 2º do Art. 40 do Decreto Municipal nº 61.150/2022).
    - Somas inferiores a 100% por benefício decorrem da cessação irreversível de cotas de dependentes que perderam essa qualidade.

- VL_BENEF_PENSAO:
    - Preenchido proporcionalmente à cota apenas quando ausente na origem, mantendo os valores originais nos demais casos.
    - Piso de salário mínimo (R$ 1.621,00) aplicado exclusivamente aos benefícios com cota integral (100%) ativa.

- VL_CONTRIBUICAO:
    - Calculado conforme regra legal:
        - Incide apenas sobre o valor que excede o salário mínimo.
        - Aplicação de 14% sobre o excedente.
        - Valor proporcional à quota (VL_PCT_QUOTA).
    - Regras adicionais:
        - Valores ≤ salário mínimo → contribuição = 0
        - Campos nulos ou divergentes são ajustados automaticamente

- CO_CONDICAO:
    - 2 (Inválido) para dependentes inválidos
    - 1 (Válido) para os demais

- CO_DURACAO:
    - 2 (Temporário) para pensionistas menores de 21 anos (exceto filhos inválidos)
    - 1 (Vitalício) para os demais, incluindo filhos inválidos (CO_TIPO_RELACAO == 3)

- NU_TEMPO_DURACAO:
    - Calculado como o tempo restante até 21 anos para benefícios temporários

## ⚙️ Etapas do Pipeline

## 🧾 Etapas da Base de Servidor

### step01_servidor.py
    Segrega registros de servidores comissionados sem contribuição e vínculo tipo 4. Esses registros são exportados diretamente para a camada `.gold`, enquanto os demais seguem para a camada `.silver` para processamento posterior.

### step02_servidor.py
    Ajusta o campo `DT_ING_ENTE` para garantir idade mínima de 25 anos no ingresso, com base em `DT_NASC_SERVIDOR`. Se a idade for inferior, a data de ingresso é recalculada. Exibe no terminal os registros alterados e estatísticas de ajuste.

### step03_servidor.py
    Normaliza os campos `DT_ING_SERV_PUB`, `DT_ING_CARREIRA` e `DT_ING_CARGO` com base em `DT_NASC_SERVIDOR`, assegurando idade mínima de 18 anos. Se inferior, os campos são ajustados para `DT_ING_ENTE`. Garante também que `DT_ING_SERV_PUB` não seja posterior a `DT_ING_ENTE`. Exibe os 10 primeiros registros ajustados e estatísticas por campo.

### step04_servidor.py
    Classifica os servidores entre os fundos `FUNPREV (1)` e `FUNFIN (2)` conforme os Decretos Municipais nº 61.151/2022 e nº 64.144/2025:
    - `FUNFIN (2)`: Admitidos até 27/12/2018, nascidos após 28/02/1957, e não aderentes à previdência complementar (`IN_PREV_COMP == "2"`).
    - `FUNPREV (1)`: Demais casos, incluindo os que aderiram ao RPC (`IN_PREV_COMP == "1"`).
    Exibe contagem por tipo de fundo no terminal.

### step05_servidor.py
    Ajusta os campos `VL_BASE_CALCULO` e `VL_REMUNERACAO` conforme critérios:
    - Não podem ser nulos.
    - Devem ser ≥ R$ (salário mínimo).
    - Devem ser ≤ `VL_TETO_ESPECIFICO`.
    Exibe estatísticas de ajustes por tipo de valor.

### step06_servidor.py
    Recalcula `VL_CONTRIBUICAO` como 14% sobre a totalidade de `VL_BASE_CALCULO` (art. 23 do Decreto Municipal nº 61.151/2022), inclusive para valores iguais ao salário mínimo. Exibe quantidade de registros ajustados e os 10 primeiros exemplos.

### step07_servidor.py
    Realiza ajustes complementares:
    - Preenche `CO_CRITERIO_ELEGIBILIDADE` com 1 se estiver vazio.
    - Ajusta `CO_PODER` e `CO_TIPO_PODER` com base em `NO_ORGAO`, incluindo TCM como tipo 1.
    - Limita `NU_TEMPO_RGPS` ao teto atuarial de 22.280 meses.
    Exibe estatísticas de ajustes por campo.

### step08_servidor.py
    Exporta o resultado final da base de servidores da camada `.silver` para `.xlsx` na camada `.gold`, consolidando os dados tratados. Remove colunas auxiliares `IDADE_ORIGINAL` e `IDADE_AJUSTADA`. Exibe total de registros e colunas exportadas.

### step09_servidor.py
    Valida a base final `gold/servidor_final.xlsx` usando o esquema e as regras de consistência definidas em `config/pipeline_config.json` (colunas obrigatórias, nulos críticos, duplicidades e piso salarial).

### integrador_servidor.py
    Executa todos os steps sequencialmente, capturando stdout/stderr nos logs via `loguru`. Em caso de erro, interrompe a execução e registra no arquivo `logs/integrador_servidor.log`.


## 🧾 Etapas da Base de Aposentados

### step01_aposentados.py
    Carrega e filtra os registros da base original de aposentados, preparando para os ajustes posteriores. Exporta para a camada .silver.

### step02_aposentados.py
    Ajusta campos de datas e garante consistência mínima de idade e ingresso. Aplica regras de validação conforme estrutura da base.

### step03_aposentados.py
    Normaliza campos de ingresso e aposentadoria, garantindo coerência entre datas e idade mínima. Exibe estatísticas de ajustes.

### step04_aposentados.py
    Classifica os aposentados entre fundos FUNPREV (1) e FUNFIN (2) conforme regras de elegibilidade e decretos municipais.

### step05_aposentados.py
    Valida e ajusta os valores de aposentadoria (VL_APOSENTADORIA) conforme limites legais e teto previdenciário. Exibe estatísticas.

### step06_aposentados.py
    Calcula ou ajusta o campo VL_CONTRIBUICAO com base na alíquota de 14% sobre a aposentadoria, respeitando exceções.

### step07_aposentados.py
    Realiza ajustes complementares:
    Ajusta CO_PODER e CO_TIPO_PODER com base em NO_ORGAO
    Ajusta CO_TIPO_APOSENTADORIA vazio (4 para inválidos, 2 para demais) e preenche CO_EST_CIVIL_APOSENTADO vazio com 1 (Solteiro)

### step08_aposentados.py
    Exporta o resultado final da base de aposentados da camada .silver para .xlsx na camada .gold. Remove colunas auxiliares e exibe estatísticas.

### step09_aposentados.py
    Valida a base final `gold/aposentados_final.xlsx` quanto ao esquema obrigatório, nulos críticos, duplicidades e piso previdenciário.

### integrador_aposentados.py
    Executa todos os steps sequencialmente, capturando stdout/stderr nos logs via `loguru`. Em caso de erro, interrompe a execução e registra no arquivo `logs/integrador_aposentados.log`.

## 🧾 Etapas da Base de Pensionistas

### step01_pensionistas.py
    Realiza a ingestão da base bruta de pensionistas, identificando o arquivo mais recente e carregando os dados para o pipeline. Exporta para a camada .silver.

### step02_pensionistas.py
    Aplica padronizações iniciais e ajustes básicos de dados, incluindo tratamento de campos cadastrais, datas e valores financeiros. Garante consistência mínima para as próximas etapas. Exporta para .silver.

### step03_pensionistas.py
    Executa validações cruzadas entre campos financeiros e percentuais, assegurando coerência entre VL_TOT_PENSAO, VL_BENEF_PENSAO e VL_PCT_QUOTA. Identifica e corrige inconsistências estruturais. Exporta para .silver.

### step04_pensionistas.py
    Preenche valores ausentes de benefício (`VL_BENEF_PENSAO`), total (`VL_TOT_PENSAO`) e teto específico, aplicando o piso do salário mínimo apenas aos grupos com cota integral de 100% ativa (§ 2º do Art. 40 do Decreto nº 61.150/2022) e saneando sobreposições pontuais onde a soma de cotas por benefício (`ID_PENSAO+VINC_PENSAO`) exceder 100%. Exporta para `.silver`.

### step05_pensionistas.py
    Preserva as cotas originais (`VL_PCT_QUOTA`) sem redistribuição entre dependentes remanescentes (§ 2º do Art. 40 do Decreto nº 61.150/2022), calculando o percentual exclusivamente nos registros em que o campo permanecer vazio. Exporta para `.silver`.


### step06_pensionistas.py
    Aplica a regra legal de contribuição previdenciária:
    - Calcula a contribuição considerando 14% sobre o valor que excede o salário mínimo
    - Aplica proporcionalidade com base em VL_PCT_QUOTA
    - Define contribuição igual a 0 para pensões menores ou iguais ao salário mínimo
    - Trata valores nulos e atualiza apenas registros com divergência

### step07_pensionistas.py
    Executa os ajustes cadastrais finais:

    - Preenche CO_TIPO_RELACAO ausente com valor padrão
    - Define CO_CONDICAO com base no tipo de relação
    - Calcula a idade do pensionista
    - Classifica a duração do benefício (temporário ou vitalício)
    - Calcula o tempo restante da pensão temporária

### step08_pensionistas.py
    Realiza a exportação final da base para a camada gold:
    - Lê os dados consolidados do step07
    - Remove colunas auxiliares utilizadas no processamento
    - Exporta a base final para formato Excel (pensionistas_final.xlsx)
    - Valida integridade entre registros de entrada e saída

    Gera a base final pronta para análise atuarial.

### step09_pensionistas.py
    Valida a base final `gold/pensionistas_final.xlsx` quanto ao esquema obrigatório, nulos críticos e limites válidos de cota por benefício (`ID_PENSAO+VINC_PENSAO`), admitindo somas inferiores a 100% devido à cessação irreversível de cotas.

### integrador_pensionistas.py
    Executa todos os steps sequencialmente, capturando stdout/stderr nos logs via `loguru`. Em caso de erro, interrompe a execução e registra no arquivo `logs/integrador_pensionistas.log`.

## 📤 Desenvolvedor
    Lucas Alves Gouveia | 
    Diretor Técnico da Divisão de Dados | 
    IPREM-SP

## Atualização README.md
    Data da última atualização: 18/12/2026