# Planejamento da segurança viária e governança da circulação no espaço urbano: dados e procedimentos de pesquisa

Repositório de produção de dados e procedimentos de pesquisa da dissertação de mestrado *Planejamento da segurança viária e governança da circulação no espaço urbano: a controvérsia da Faixa Azul e os tensionamentos da Visão Zero na cidade de São Paulo (2021-2026)*, de Aline Conceição Abrantes da Silva, Programa de Pós-Graduação em Planejamento e Gestão do Território (PPGPGT), Universidade Federal do ABC, sob orientação da Profa. Dra. Silvana Zioni.

O repositório reúne apenas o que produz e confere os dados: tratamento das bases, análises espaciais, instrumento de pesquisa e índice do corpus. O texto da dissertação, as figuras, os mapas diagramados e os arquivos de formatação ficam fora dele.

## Estrutura

```
instrumento/            planilha-instrumento de pesquisa (corpus, codebook, tipologia de aderência, conferência de arquivos)
corpus/                 índice do corpus documental e nota de método (os documentos não estão no repositório)
data/raw/               dados de entrada, como obtidos das fontes
data/processed/         dados tratados, gerados pelos scripts; data/processed/R traz as mesmas saídas geradas em R
data/processed/geo/     bases georreferenciadas de sinistros e óbitos
data/processed/camadas/ bases espaciais da pesquisa em shapefile (EPSG:31983) e densidade de kernel em GeoTIFF
scripts/python/         tratamento (01 a 06) e análises espaciais (geo/)
scripts/R/              tratamento em R (01 a 05), com as mesmas definições e as mesmas saídas do Python
outputs/tabelas/        tabela municipal da RMSP
outputs/validacao/      conferência dos números do texto e estatísticas espaciais
```

## Como reproduzir

Requisitos: Python 3.11 ou superior (`pip install -r requirements.txt`) e, para a versão em R, R 4.3 ou superior com `data.table` e `readxl`.

```bash
bash run_all.sh      # Python, da raiz do repositório
bash run_all_R.sh    # R, da raiz do repositório
```

O tratamento lê os microdados do Infosiga em `data/raw/infosiga` (arquivos `.csv.gz`). Para usar os `.csv` descompactados de outra pasta, defina `INFOSIGA_DIR`.

| Script | Faz | Saídas |
|---|---|---|
| `01_infosiga` | séries anuais de óbitos e vítimas, participação e letalidade de motociclistas, turno, corredores do ABC | `infosiga_*.csv` |
| `02_sim` | tabelas do TabNet/SIM (capital, ABC, Estado, Brasil) e do SIH/SUS; volume e severidade | `sim_*.csv`, `sih_*.csv`, `volume_severidade.csv` |
| `03_detran` | frota ativa e condutores habilitados por município | `detran_*.csv` |
| `04_censo` | rendimento do responsável (Censo 2022), IVS 2010 e correlações no ABC | `abc_*.csv`, `censo2022_*.csv` |
| `05_tipologia` | posições da tipologia de aderência e codificação midiática (instrumento, abas 18 e 27) | `tipologia_*.csv`, `codificacao_midiatica.csv` |
| `06_geo_infosiga` | bases georreferenciadas de sinistros e de óbitos de motociclistas na RMSP | `geo/*.csv.gz` |
| `geo/geo_base.py` | procedimentos espaciais comuns: área de estudo, traçado aproximado da Faixa Azul pelos sinistros georreferenciados, fases de implantação, setores da capital, grade hexagonal de 1 km, kernel quártico, tabela municipal | (módulo) |
| `geo/estatisticas_espaciais.py` | estatísticas espaciais citadas no texto: proximidade dos óbitos à Faixa Azul, setores, corredores do ABC, hexágonos críticos, favelas, taxas municipais por frota e correlações | `outputs/validacao/estatisticas_mapas.*`, `outputs/tabelas/tabela_municipios_rmsp.csv` |
| `geo/camadas.py` | bases espaciais em shapefile e GeoTIFF | `data/processed/camadas/` |

## Procedimentos espaciais

- **Área de estudo:** município de São Paulo e os sete municípios do ABC Paulista; RMSP (39 municípios) nas análises municipais.
- **Traçado da Faixa Azul:** não há base geográfica oficial do dispositivo. O traçado é aproximado pelos sinistros georreferenciados (2019 em diante) nos logradouros com Faixa Azul (`geo/fa_vias.py`), mantidos os pontos com ao menos quatro vizinhos a 300 m no mesmo logradouro. As fases seguem o histórico de implantações da CET-SP.
- **Proximidade:** óbitos a até 100 m e 250 m dos pontos do traçado.
- **Setores da capital:** quadrado central de 16 km em torno do marco zero e quadrantes norte, sul, leste e oeste.
- **Hexágonos:** grade de cerca de 1 km (lado de 577,35 m); críticos com cinco ou mais óbitos de 2022 a 2026.
- **Kernel:** quártico, raio de 1 km, células de 100 m, em óbitos por km².
- **Favelas e comunidades urbanas:** IBGE, 2022, com faixas de 250 m e 500 m.
- **Taxa municipal:** óbitos de motociclistas por ano (média de 2022 a 2025) por 10 mil motocicletas da frota ativa.

## Definições adotadas

- **Óbito:** `gravidade_lesao == "FATAL"`. **Vítima:** gravidade diferente de ILESO e de NAO DISPONIVEL. **Motociclista:** `modo_transporte_vitima == "MOTOCICLETA"`. **Ano:** do sinistro. **Capital:** código IBGE 3550308.
- O cadastro de pessoas do Infosiga só traz vítimas não fatais a partir de 2019; letalidade e turno começam em 2019.
- 2026 é ano parcial, de janeiro a setembro (extração de outubro de 2026).
- **Corredores do ABC:** sinistros com ao menos uma motocicleta, em todas as grafias do logradouro registradas no município.
- **Motocicleta na frota:** tipos motociclo e motoneta do cadastro do DETRAN-SP. **Habilitado para motocicleta:** categoria iniciada por A. **EAR:** exercício de atividade remunerada.
- **SIM:** grupos CID-10 V01-V89 (todos os modos) e V20-V39 (motociclistas e ocupantes de triciclo motorizado).

## Fontes dos dados de entrada

| Pasta | Fonte | Referência |
|---|---|---|
| `data/raw/infosiga` | Infosiga SP, microdados abertos de sinistros e pessoas (https://www.infosiga.sp.gov.br) | extração de out/2026, dados até set/2026 |
| `data/raw/sim` | Ministério da Saúde, SIM/TabNet, óbitos por causas externas; Brasil V20-V39 por residência em `brasil_V20-V39_residencia_por_ano` (um arquivo por ano; o de 2018 vem por categoria CID); Estado de SP V20-V39 em `estado_sp_V20-V39_por_ano` (residência 2015-2025, ocorrência 2016-2025); municípios de SP V20-V39 em `municipios_sp_V20-V39_por_ano` (2015-2025, mensal; residência de 2022 vem da extração anual) | extrações de nov e dez/2026; 2025 preliminar e 2026 prévia |
| `data/raw/sih` | Ministério da Saúde, SIH/SUS, internações por causas externas, V20-V29 e V30-V39, por município de internação e mês de atendimento  | extração de 20/12/2026, jan/2015 a out/2026 |
| `data/raw/detran` | DETRAN-SP, dados abertos de frota ativa e condutores habilitados, agregados por município | referência out/2026; os arquivos originais estão na pasta `dados` do corpus |
| `data/raw/censo` | IBGE, Censo 2022, agregados por municípios, rendimento do responsável (V06004) | 2026 |
| `data/raw/ivs` | Ipea, Atlas da Vulnerabilidade Social, base bruta de São Paulo (IVS 2010 e dimensões); renda per capita 2010 (FGV, 2011), ABC | |
| `data/raw/cet` | CET-SP, histórico de implantações da Faixa Azul (resposta LAI) | até jul/2025 |
| `data/raw/geo` | IBGE, malha municipal 2022; GeoSEADE, ferrovias e rodovias; IBGE, favelas e comunidades urbanas 2022 (recorte RMSP) | |

A conferência ponto a ponto dos números do texto está em `outputs/validacao/VALIDACAO.md`.

## Licença

Código sob licença MIT (`LICENSE`). Instrumento de pesquisa: todos os direitos reservados à autora até a defesa. Os dados de entrada pertencem às respectivas fontes públicas.
