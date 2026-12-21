# Validação dos dados

Conferência ponto a ponto dos dados citados na dissertação pela reexecução integral do tratamento a partir dos dados de entrada depositados em `data/raw`. Os scripts em Python e em R produzem saídas idênticas (`data/processed` e `data/processed/R`). As referências a figuras e mapas indicam onde cada valor aparece no texto.

## Conferem com a reexecução

| Trecho | Valor no texto | Origem da conferência |
|---|---|---|
| 1.1 e Figura 1 | Estado: óbitos 6.326 → 6.129; motociclistas 1.877 → 2.646 (+41,0%); capital 1.100 → 1.038; motociclistas 355 → 477 (+34,4%) | `01_infosiga` |
| 5.9 e Figura 6 | participação dos motociclistas: Estado 29,7% → 43,2% (46,0% em 2026); capital 32,3% → 46,0% (48,5% em 2026) | `01_infosiga` |
| 5.9 | jan-set 2026 x jan-set 2025: capital +4,4% (377 x 361); Estado +1,2% (2.026 x 2.001) | microdados mensais |
| 5.9 e Figura 7 | letalidade 2,53% (2019), 3,59% (2025), 3,69% (2026) | `01_infosiga` |
| 5.7 e Figura 4 | Prestes Maia 21 a 31 (2019-2024) e 47 (2025); Lions 18 a 34 e 48 | `01_infosiga` |
| 5.8 e Figura 5 | SIM capital por ocorrência: 266 em 2018; 41 x 414 (2022); 73 x 493 (2024) | `02_sim` |
| 6.5.1 e Figuras 11 a 13 | frota ABC 18,6%; média estadual 21,6%; Diadema 26,0%; Mauá 20,9%; renda x frota r = -0,49, ρ = -0,32; renda x IVS ρ = -0,96 | `03_detran`, `04_censo` |
| 6.5.2 e Figura 14 | 482.372 habilitados A (31,1%); 202.368 com EAR (42,0%); Estado 44,1% e 34,3%; Diadema 48,3%; renda x EAR r = -0,81, ρ = -0,89; IVS x EAR 0,78 e 0,86 | `03_detran`, `04_censo` |
| 6.5.4 e Figura 15 | ABC 2015-2025: 704 por residência, 650 por ocorrência (-7,7%); Mauá -52%; Rio Grande da Serra -58% (v34) | `02_sim` |
| 6.1 e Figuras 9 e 10 | 78 julgamentos: 7 acoplados, 1 tácito, 15 cerimoniais, 31 ausentes, 17 invertidos, 7 n.a.; municipal 12/24/40/24%; federal 19/58/19%; academia 73%; imprensa 72/17/11% | `05_tipologia` |
| 5.x e Mapa 2 | 2.480 óbitos com coordenada; 346 (14,0%) a até 100 m; 18,3% a até 250 m; capital 16,5%; ABC 3,7%; 11% a 16% por ano; 119 hexágonos, 29%, 71 sem Faixa Azul | `mapas/estatisticas_mapas.py` |
| 5.x e Mapas 2 a 8 | 2.480 óbitos com coordenada; 346 (14,0%) a até 100 m; 18,3% a até 250 m; capital 16,5%; ABC 3,7%; 11% a 16% por ano; 119 hexágonos, 29%, 71 sem Faixa Azul; setores por fase, corredores do ABC, hexágonos críticos, favelas e taxas municipais por frota | `geo/estatisticas_espaciais.py` |

## Estatísticas espaciais (21/12/2026)

As estatísticas espaciais passaram a ser calculadas por `scripts/python/geo/estatisticas_espaciais.py`, separado do desenho dos mapas. A reexecução reproduz integralmente `estatisticas_mapas.txt` e todas as entradas de `estatisticas_mapas.json` usadas no texto (setores por fase, corredores do ABC, hexágonos críticos e kernel, favelas, taxas municipais e correlações de Spearman), e a tabela municipal da RMSP (`outputs/tabelas/tabela_municipios_rmsp.csv`) é idêntica à anterior. Os recortes locais das análises dos Mapas 5 e 6 usam janelas retangulares com a mesma razão largura/altura de antes (`geo_base.janela`).

## Histórico: v34 (série municipal do SIM, 2015-2025)

| Trecho | v33 | v34 |
|---|---|---|
| 5.8 e Figura 5b | motociclistas 2019-2025; 41 x 414 (2022), 73 x 493 (2024) | 2015-2025: SIM próximo do Infosiga em 2015, 2016, 2019 e 2021; 467 x 291 em 2020; 45 em 2018; no máximo 73 por ano desde 2022, contra 404 a 493 |
| 5.9 | | a razão óbitos/internações não é calculada para a capital, pela falha descrita na 5.8 |
| 6.5.4 e Figura 15 | 2019-2025: 492 x 450, -8,5%; Mauá -49%, Rio Grande da Serra -44%; Infosiga 694 (+54,2%) | 2015-2025: 704 x 650, -7,7%; Mauá -52%, Rio Grande da Serra -58%; Infosiga 993 (+52,8%) |

A série municipal mensal confere com as extrações anuais de 2019 a 2025 (diferença de 1 óbito na capital por residência em 2025). A residência de 2022 não veio na nova extração e é complementada pela anual. Correção de código: `01_infosiga.py` passou a ler os arquivos `.csv.gz` do repositório (antes só encontrava `.csv` descompactados via `INFOSIGA_DIR`); saídas idênticas.

## Histórico: v33

Estado de SP no parágrafo de volume e severidade (5.9): internações SUS 19.564 → 36.869 (+88,5%); óbitos SIM V20-V39 por residência 1.485 → 1.920 (+29,3%); 7,6 → 5,2 óbitos por 100 internações (`volume_severidade.csv`). Os totais estaduais conferem com a soma dos municípios de 2019 a 2024; em 2025 a nova extração traz 20 óbitos a mais (dados preliminares atualizados), o que deixa levemente desatualizados os valores municipais de 2025 usados nas Figuras 5 e 15.

## Histórico: v32 (20/12/2026, bases de saúde completas)

| Trecho | Mudança | Fonte |
|---|---|---|
| 5.9, novo parágrafo após a Figura 7 | volume e severidade 2015-2025: internações SUS 100.766 → 175.782 (+74,4%); óbitos +33,5%; 12,0 → 9,7 → cerca de 9,3 óbitos por 100 internações; capital 4.054 → 9.119 (+125%) | `volume_severidade.csv`, `sih_internacoes_motociclistas_anual.csv` |
| 6.5.1 | capital humano x frota: 0,755 → 0,75 (p = 0,052); Spearman 0,63 confere | `abc_correlacoes.csv`, base bruta do Atlas IVS |
| 6.5.2 | nova associação: capital humano x atividade remunerada, Pearson 0,90 e Spearman 0,95 | `abc_correlacoes.csv` |
| Referências | Brasil (2026f), SIH/SUS | |

SIM Brasil 2018 = 11.479 (arquivo por categoria CID; o script soma V20-V29 e V30-V39). Série nacional 2015-2025 completa.

## Histórico: v31 (20/12/2026, após a reextração do SIM Brasil)

| Trecho | v30 | v31 | Motivo |
|---|---|---|---|
| 1.2 e Figura 1 | Brasil, motociclistas: 12.126 → 15.855 (+30,8%) | 12.126 → 16.184 (+33,5%) | reextração do TabNet V20-V39 por residência; 2015 confere, 2025 foi atualizado pelos dados preliminares |

A aceleração a partir de 2023 citada no texto se mantém: 12.090 (2022), 13.521 (2023), 15.500 (2024), 16.184 (2025). Fonte: `sim_brasil_motociclistas_anual.csv`. O ano de 2018 não foi baixado (o arquivo de 2016 veio três vezes); não afeta o texto, que usa 2015 e 2025.

## Histórico: v30

| Trecho | v29 | v30 | Motivo |
|---|---|---|---|
| Figura 4 | Prestes Maia 30 e 27 (2023-2024); Lions 31 (2024) | 31, 28 e 32 | tabela vinha de extração anterior e divergia do texto |
| 5.9 e Figura 8 | madrugada 9,08%; noite 3,29% | 9,16%; 3,31% | pareamento completo pessoas x sinistros |
| 5.8 | SIM estadual = 70% a 80% do Infosiga | 84% a 107% no conjunto dos modos | 70% a 75% vale só para motociclistas, de 2022 a 2025 |
| Mapa 2 | sul 12%, oeste 7%, norte 5% | 15%, 6%, 4%, com a definição dos setores | setores refeitos por quadrantes a partir do marco zero |
| Mapa 3 | 20,6%, 35,8%, 887, 33,8%, 58,8% | 20,7%, 35,9%, 891, 33,9%, 58,9% | recálculo com o script depositado |

## Pendências e limites

- **Razão entre óbitos e internações na capital e no ABC.** Não é calculada: o campo de ocorrência do SIM falha na capital em anos específicos (seção 5.8), e os números do ABC são pequenos demais para uma razão anual estável.
- **Números extraídos de documentos** (relatórios da CET-SP, portarias, notas, matérias) não dependem de cálculo e foram conferidos contra a aba 22 (Números em Disputa) e a aba 23 (Checagem e Alertas) do instrumento; os alertas registrados ali já estavam resolvidos no texto.

## Base complementar de saúde

As internações de motociclistas no SUS, agora citadas na seção 5.9, (SIH/SUS, V20-V29 e V30-V39, por local de internação e mês de atendimento) estão em `data/raw/sih` e consolidadas por ano em `data/processed/sih_internacoes_motociclistas_anual.csv` para Brasil, capital e ABC. No Brasil, passam de 100.766 em 2015 para 175.782 em 2025 (+74,4%).

## Observações de método

- Os p-valores de Spearman diferem entre Python (aproximação assintótica) e R (exato): por exemplo, renda x frota p = 0,48 e 0,50. O texto não cita esses p-valores.
- A base georreferenciada gerada por `06_geo_infosiga.py` reproduz exatamente os 7.735 sinistros com óbito de motociclista usados nos mapas; a base geral de sinistros da RMSP difere em 30 registros (0,006%) por filtro de coordenadas, sem efeito nas estatísticas.
- Citações e referências foram cruzadas automaticamente: todas as chamadas do texto têm entrada correspondente.
