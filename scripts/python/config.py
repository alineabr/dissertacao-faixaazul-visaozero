"""Caminhos e convenções comuns a todos os scripts Python do repositório."""
import os
RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RAW = os.path.join(RAIZ, "data", "raw")
PROC = os.path.join(RAIZ, "data", "processed")
FIG = os.path.join(RAIZ, "outputs", "figuras")
for d in (PROC, FIG, os.path.join(FIG, "vetor")):
    os.makedirs(d, exist_ok=True)
ABC = {"3513801": "DIADEMA", "3529401": "MAUA", "3543303": "RIBEIRAO PIRES", "3544103": "RIO GRANDE DA SERRA",
       "3547809": "SANTO ANDRE", "3548708": "SAO BERNARDO DO CAMPO", "3548807": "SAO CAETANO DO SUL"}
NOMES = {"DIADEMA": "Diadema", "MAUA": "Mauá", "RIBEIRAO PIRES": "Ribeirão Pires", "RIO GRANDE DA SERRA": "Rio Grande da Serra",
         "SANTO ANDRE": "Santo André", "SAO BERNARDO DO CAMPO": "São Bernardo do Campo", "SAO CAETANO DO SUL": "São Caetano do Sul"}
CAPITAL = "3550308"
NAVY, ROXO, CLARO, CINZA, GRADE = "#1F4E79", "#7030A0", "#9DB7CE", "#5F5F5F", "#E3E3E3"
