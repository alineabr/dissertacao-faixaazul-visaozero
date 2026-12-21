#!/usr/bin/env bash
# Reexecuta o tratamento em R (mesmas saídas do Python, em data/processed/R). Rode da raiz do repositório.
set -euo pipefail
for s in 01_infosiga 02_sim 03_detran 04_censo 05_tipologia; do echo "== $s"; Rscript "scripts/R/$s.R"; done
