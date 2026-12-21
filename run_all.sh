#!/usr/bin/env bash
# Reexecuta todo o tratamento em Python e gera figuras, gráficos editáveis e mapas. Rode da raiz do repositório.
set -euo pipefail
cd scripts/python
for s in 01_infosiga 02_sim 03_detran 04_censo 05_tipologia 06_geo_infosiga 10_figuras 11_graficos_pptx; do
  echo "== $s"; python3 "$s.py"
done
cd mapas
python3 mapas.py && python3 estatisticas_mapas.py
python3 exporta_camadas.py
# projeto QGIS: exige o Python do QGIS (PyQGIS); ajuste o interpretador se necessário
${PYQGIS:-python3} projeto_qgis.py || echo "PyQGIS indisponível: projeto QGIS não refeito"
echo "concluído"
