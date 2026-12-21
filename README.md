# Faixa Azul e Visão Zero: dados, código e produtos de dados

Repositório de reprodutibilidade do tratamento de dados da dissertação *A Faixa Azul como controvérsia tecnopolítica* (Aline Conceição Abrantes da Silva, PPGPGT-UFABC, orientação da Profa. Dra. Silvana Zioni). Reúne os dados de entrada, o código de tratamento em Python e em R, os dados tratados e os produtos de dados: figuras, gráficos editáveis, mapas e projeto QGIS.

O texto da dissertação não faz parte deste repositório.

## Estrutura

```
data/raw/          dados de entrada, como obtidos das fontes
data/processed/    dados tratados pelos scripts (data/processed/R: as mesmas saídas geradas em R)
instrumento/       planilha-instrumento de pesquisa (corpus, codificação e tipologia; entrada de 05_tipologia)
corpus/            índice do corpus documental (os documentos ficam fora do repositório)
scripts/python/    tratamento (01 a 06), figuras (10), gráficos editáveis (11) e mapas (mapas/)
scripts/R/         tratamento em R (01 a 05), com as mesmas definições e saídas
outputs/figuras/   figuras em PNG (300 dpi), SVG e PDF
outputs/mapas/     série cartográfica em PNG e PDF vetorial, e tabela municipal
outputs/           gráficos editáveis (PowerPoint, gráficos nativos)
outputs/validacao/ conferência dos valores e estatísticas espaciais
qgis/              projeto QGIS, camadas (shapefile e GeoTIFF), estilos e layouts exportados
```

## Como reproduzir

Python 3.11 ou superior:

```bash
pip install -r requirements.txt
bash run_all.sh            # tratamento, figuras, gráficos e mapas
```

R 4.3 ou superior, com `data.table` e `readxl`, a partir da raiz:

```bash
bash run_all_R.sh
```

O projeto QGIS é refeito com o Python do próprio QGIS (PyQGIS, QGIS 3.28 ou superior): `scripts/python/mapas/projeto_qgis.py`. O `run_all.sh` tenta essa etapa com o interpretador indicado em `PYQGIS`.

| Script | Faz | Saídas |
|---|---|---|
| `01_infosiga` | séries anuais de óbitos e vítimas, turno, corredores do ABC, óbitos por município | `infosiga_*.csv` |
| `02_sim` | SIM/TabNet (Brasil, Estado, capital, ABC), SIH/SUS e razão entre óbitos e internações | `sim_*.csv`, `sih_*.csv`, `volume_severidade.csv` |
| `03_detran` | frota ativa e condutores habilitados por município | `detran_*.csv` |
| `04_censo` | rendimento do responsável (Censo 2022), IVS 2010 e dimensões, correlações no ABC | `abc_*.csv`, `censo2022_*.csv` |
| `05_tipologia` | posições da tipologia de aderência e codificação midiática (instrumento, abas 18 e 27) | `tipologia_*.csv`, `codificacao_midiatica.csv` |
| `06_geo_infosiga` | bases georreferenciadas de sinistros e óbitos da RMSP | `geo/*.csv.gz` |
| `10_figuras` | Figuras 1 a 15 | `outputs/figuras/` |
| `11_graficos_pptx` | gráficos nativos editáveis e mapas | `outputs/*.pptx` |
| `mapas/mapas.py` | Mapas 1 a 8 e dois complementares, densidade de kernel em GeoTIFF, estatísticas e extensões | `outputs/mapas/`, `qgis/`, `outputs/validacao/` |
| `mapas/estatisticas_mapas.py` | estatísticas de proximidade à Faixa Azul, setores, hexágonos e favelas | `outputs/validacao/estatisticas_mapas.txt` |
| `mapas/exporta_camadas.py` | camadas dos mapas em shapefile (EPSG:31983) | `qgis/camadas/` |
| `mapas/projeto_qgis.py` | projeto QGIS com estilos e layouts de impressão | `qgis/` |

## Definições

- **Óbito:** `gravidade_lesao == "FATAL"` no Infosiga; no SIM, causa básica nos grupos CID-10 indicados. **Vítima:** lesão registrada, excluídos ilesos e registros sem informação (o Infosiga só traz vítimas não fatais a partir de 2019). **Motociclista:** `modo_transporte_vitima == "MOTOCICLETA"`; grupos V20 a V39 no SIM e no SIH.
- **Ano:** do sinistro. **Capital:** código IBGE 3550308. 2026 é ano parcial, de janeiro a setembro.
- **Corredores do ABC:** sinistros com ao menos uma motocicleta nas avenidas Lions (São Bernardo do Campo) e Prestes Maia (Santo André), em todas as grafias registradas.
- **Frota de motocicletas:** motociclos e motonetas do DETRAN-SP. **Habilitado para motocicleta:** categoria iniciada por A. **EAR:** exercício de atividade remunerada.
- **Traçado da Faixa Azul:** sinistros georreferenciados registrados nos logradouros com Faixa Azul desde 2019, filtrados para descartar pontos isolados; aproxima o eixo das vias sinalizadas. Fases de implantação segundo o histórico oficial da CET-SP.
- **Densidade:** kernel quártico, raio de 1 km, células de 100 m, em óbitos por km² acumulados em 2022 a 2026.
- **Óbitos por frota:** óbitos de motociclistas por ano (2022 a 2025), por município do sinistro, por 10 mil motocicletas da frota de outubro de 2026.

## Fontes dos dados de entrada

| Pasta | Fonte | Referência |
|---|---|---|
| `data/raw/infosiga` | Infosiga SP, microdados abertos de sinistros e pessoas | extração de out/2026, dados até set/2026 |
| `data/raw/sim` | Ministério da Saúde, SIM/TabNet, óbitos por causas externas: Brasil V20-V39 por ano; Estado e municípios de SP V20-V39 por ano (residência e ocorrência); capital e ABC V01-V89 | extrações de nov e dez/2026 |
| `data/raw/sih` | Ministério da Saúde, SIH/SUS, internações V20-V29 e V30-V39 por município de internação e mês | dez/2026, jan/2015 a out/2026 |
| `data/raw/detran` | DETRAN-SP, frota ativa e condutores habilitados, agregados por município | out/2026 |
| `data/raw/censo` | IBGE, Censo 2022, agregados por municípios, rendimento do responsável (V06004) | 2026 |
| `data/raw/ivs` | Ipea, Atlas da Vulnerabilidade Social, base bruta de São Paulo; renda per capita 2010 (FGV) | IVS 2010 |
| `data/raw/cet` | CET-SP, histórico de implantações da Faixa Azul (resposta a pedido de acesso à informação) | até jul/2025 |
| `data/raw/geo` | IBGE, malha municipal 2022 e favelas e comunidades urbanas (recorte RMSP); GeoSEADE, rodovias e ferrovias | |

A conferência dos valores e as pendências estão em `outputs/validacao/VALIDACAO.md`.

## Licença

Código sob licença MIT (`LICENSE`). Dados de entrada pertencem às respectivas fontes públicas. Figuras, mapas e instrumento: todos os direitos reservados à autora.
