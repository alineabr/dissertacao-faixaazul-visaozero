#!/usr/bin/env bash
# Reexecuta todo o tratamento e as análises espaciais em Python. Rode da raiz do repositório.
set -euo pipefail
cd scripts/python
for s in 01_infosiga 02_sim 03_detran 04_censo 05_tipologia 06_geo_infosiga; do
  echo "== $s"; python3 "$s.py"
done
cd geo
echo "== estatisticas_espaciais"; python3 estatisticas_espaciais.py
echo "== camadas"; python3 camadas.py
echo "concluído"
