# Validação dos dados tratados

Conferência dos valores produzidos pelo tratamento, feita pela reexecução integral a partir de `data/raw`. As versões em Python e em R produzem os mesmos resultados (`data/processed` e `data/processed/R`). As estatísticas espaciais estão em `estatisticas_mapas.txt` e `estatisticas_mapas.json`, gravadas pelos próprios scripts de mapas.

## Valores conferidos

| Produto (seção e figura) | Valor conferido | Script |
|---|---|---|
| 1.1 e Figura 1 | Estado: óbitos 6.326 → 6.129; motociclistas 1.877 → 2.646 (+41,0%); capital 1.100 → 1.038; motociclistas 355 → 477 (+34,4%) | `01_infosiga` |
| 5.9 e Figura 6 | participação dos motociclistas: Estado 29,7% → 43,2% (46,0% em 2026); capital 32,3% → 46,0% (48,5% em 2026) | `01_infosiga` |
| 5.9 | jan-set 2026 x jan-set 2025: capital +4,4% (377 x 361); Estado +1,2% (2.026 x 2.001) | microdados mensais |
| 5.9 e Figura 7 | letalidade 2,53% (2019), 3,59% (2025), 3,69% (2026) | `01_infosiga` |
| 5.7 e Figura 4 | Prestes Maia 21 a 31 (2019-2024) e 47 (2025); Lions 18 a 34 e 48 | `01_infosiga` |
| 5.8 e Figura 5 | SIM capital por ocorrência: 266 em 2018; 41 x 414 (2022); 73 x 493 (2024) | `02_sim` |
| 6.5.1 e Figuras 11 a 13 | frota ABC 18,6%; média estadual 21,6%; Diadema 26,0%; Mauá 20,9%; renda x frota r = -0,49, ρ = -0,32; renda x IVS ρ = -0,96 | `03_detran`, `04_censo` |
| 6.5.2 e Figura 14 | 482.372 habilitados A (31,1%); 202.368 com EAR (42,0%); Estado 44,1% e 34,3%; Diadema 48,3%; renda x EAR r = -0,81, ρ = -0,89; IVS x EAR 0,78 e 0,86 | `03_detran`, `04_censo` |
| 6.5.4 e Figura 15 | ABC 2015-2025: 704 por residência, 650 por ocorrência (-7,7%); Mauá -52%; Rio Grande da Serra -58% | `02_sim` |
| 6.1 e Figuras 9 e 10 | 78 julgamentos: 7 acoplados, 1 tácito, 15 cerimoniais, 31 ausentes, 17 invertidos, 7 n.a.; municipal 12/24/40/24%; federal 19/58/19%; academia 73%; imprensa 72/17/11% | `05_tipologia` |
| 5.5 e Mapa 4 | 2.480 óbitos com coordenada; 346 (14,0%) a até 100 m; 18,3% a até 250 m; capital 16,5%; ABC 3,7%; 11% a 16% por ano; 119 hexágonos, 29%, 71 sem Faixa Azul | `mapas/estatisticas_mapas.py` |
| 1.1, 5.9 e Figura 1 | SIM Brasil, motociclistas (V20-V39): 12.126 (2015) → 16.184 (2025), +33,5%; internações SUS 100.766 → 175.782 (+74,4%); 12,0 → 9,2 óbitos por 100 internações | `02_sim` |
| 5.9 | Estado de SP: internações 19.564 → 36.869 (+88,5%); óbitos 1.485 → 1.920 (+29,3%); 7,6 → 5,2 óbitos por 100 internações | `02_sim` |
| 3.3 e Mapa 2 | parcela do traçado no setor central: 82% (2022), 65% (2023); zona sul na 4ª expansão: 68% | `mapas/mapas.py` |
| 3.4 e Mapa 3 | a até 100 m: Av. Lions 410 sinistros e 12 óbitos; Av. Prestes Maia 362 e 10 (2019 a 2026) | `mapas/mapas.py` |
| 5.5 e Mapa 5 | 71 hexágonos críticos sem Faixa Azul, com 427 óbitos; 26 na ampliação | `mapas/mapas.py` |
| 5.5 e Mapa 6 | ampliação: 450 óbitos, 227 a até 250 m de favela, 62 a até 100 m da Faixa Azul | `mapas/mapas.py` |
| 6.5.4 e Mapa 8 | óbitos por ano por 10 mil motocicletas: RMSP 4,3; capital 3,8; ABC 3,9; demais 5,3; ρ com renda -0,13 e com EAR -0,09 | `mapas/mapas.py` |

## Pendências e limites

- **Razão entre óbitos e internações na capital e no ABC.** Não é calculada: o campo de ocorrência do SIM falha na capital em anos específicos (seção 5.8), e os números do ABC são pequenos demais para uma razão anual estável.
- **Números extraídos de documentos** (relatórios da CET-SP, portarias, notas, matérias) não dependem de cálculo e foram conferidos contra a aba 22 (Números em Disputa) e a aba 23 (Checagem e Alertas) do instrumento.

## Base complementar de saúde

As internações de motociclistas no SUS (SIH/SUS, V20-V29 e V30-V39, por local de internação e mês de atendimento) estão em `data/raw/sih` e consolidadas por ano em `data/processed/sih_internacoes_motociclistas_anual.csv` para Brasil, capital e ABC. No Brasil, passam de 100.766 em 2015 para 175.782 em 2025 (+74,4%).

## Observações de método

- Os p-valores de Spearman diferem entre Python (aproximação assintótica) e R (exato): por exemplo, renda x frota p = 0,48 e 0,50.
- A base georreferenciada gerada por `06_geo_infosiga.py` reproduz exatamente os 7.735 sinistros com óbito de motociclista usados nos mapas; a base geral de sinistros da RMSP difere em 30 registros (0,006%) por filtro de coordenadas, sem efeito nas estatísticas.

