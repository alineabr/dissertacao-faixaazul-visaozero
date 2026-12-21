"""03_detran.py: frota ativa e condutores habilitados (DETRAN-SP, dados abertos, referência out/2026).

Motocicleta na frota = tipos MOTOCICLO + MOTONETA do cadastro (definição que reproduz os valores publicados);
habilitado para motocicleta = categoria que começa por A; EAR = exercício de atividade remunerada.
"""
import os
import pandas as pd
from config import RAW, PROC, ABC, NOMES
D = os.path.join(RAW, "detran")
fr = pd.read_csv(os.path.join(D, "detran_frota_ativa_municipios_202610.csv"), sep=";")
hb = pd.read_csv(os.path.join(D, "detran_condutores_habilitados_municipios_202610.csv"), sep=";")
est = pd.read_csv(os.path.join(D, "detran_condutores_estado_202610.csv"), sep=";")
media = 100 * fr.moto.sum() / fr.total.sum()
abc = fr[fr.mun.isin(ABC.values())].merge(hb, on="mun")
abc["nome"] = abc.mun.map(NOMES)
abc = abc.rename(columns={"pct": "frota_pct"})
abc.to_csv(os.path.join(PROC, "detran_abc.csv"), sep=";", index=False)
fr.rename(columns={"pct": "frota_pct"}).merge(hb, on="mun").to_csv(os.path.join(PROC, "detran_municipios_sp.csv"), sep=";", index=False)
print(abc[["nome", "frota_pct", "pct_catA", "pct_ear"]].round(1).to_string(index=False))
print("média estadual de motos na frota: %.1f%% | ABC agregado: %.1f%%" % (media, 100 * abc.moto.sum() / abc.total.sum()))
print("ABC: condutores %d | cat. A %d (%.1f%%) | cat. A com EAR %d (%.1f%%)" % (
    abc.condutores.sum(), abc.catA.sum(), 100 * abc.catA.sum() / abc.condutores.sum(),
    abc.catA_ear.sum(), 100 * abc.catA_ear.sum() / abc.catA.sum()))
print("Estado: cat. A %.1f%% | EAR %.1f%%" % (est.pct_catA[0], est.pct_ear[0]))
