"""01_infosiga.py: agrega os microdados abertos do Infosiga SP (pessoas e sinistros).

Definições usadas em toda a dissertação:
- óbito: gravidade_lesao == "FATAL"; vítima: gravidade_lesao diferente de "ILESO" e de "NAO DISPONIVEL";
- motociclista: modo_transporte_vitima == "MOTOCICLETA"; ano: ano do sinistro;
- capital: cod_ibge 3550308.
Entrada: data/raw/infosiga/pessoas_*.csv e sinistros_*.csv (portal Infosiga SP, extração de out/2026).
Saída: data/processed/infosiga_series_anuais.csv, infosiga_turno_moto.csv, infosiga_corredores_abc.csv.
"""
import glob, os, sys
import pandas as pd
RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RAW = os.environ.get("INFOSIGA_DIR", os.path.join(RAIZ, "data", "raw", "infosiga"))
OUT = os.path.join(RAIZ, "data", "processed")
os.makedirs(OUT, exist_ok=True)
kw = dict(sep=";", encoding="latin1", dtype=str, low_memory=False)

pes = pd.concat([pd.read_csv(f, usecols=["id_sinistro", "cod_ibge", "modo_transporte_vitima", "gravidade_lesao", "ano_sinistro"], **kw)
                 for f in sorted(glob.glob(os.path.join(RAW, "pessoas_*.csv*")))])
sin = pd.concat([pd.read_csv(f, usecols=["id_sinistro", "ano_sinistro", "turno", "logradouro", "municipio", "cod_ibge", "qtd_motocicleta"], **kw)
                 for f in sorted(glob.glob(os.path.join(RAW, "sinistros_*.csv*")))])
pes["ano"] = pes.ano_sinistro.astype(int)
pes["fatal"] = pes.gravidade_lesao.str.strip().eq("FATAL")
pes["vitima"] = ~pes.gravidade_lesao.str.strip().isin(["ILESO", "NAO DISPONIVEL"]) & pes.gravidade_lesao.notna()
pes["moto"] = pes.modo_transporte_vitima.str.strip().eq("MOTOCICLETA")
pes["cap"] = pes.cod_ibge.str.strip().eq("3550308")

g = pes.groupby("ano")
ser = pd.DataFrame({
    "estado_obitos": g.fatal.sum(),
    "estado_moto": pes[pes.moto].groupby("ano").fatal.sum(),
    "estado_vitimas_moto": pes[pes.moto].groupby("ano").vitima.sum(),
    "capital_obitos": pes[pes.cap].groupby("ano").fatal.sum(),
    "capital_moto": pes[pes.cap & pes.moto].groupby("ano").fatal.sum(),
}).fillna(0).astype(int).reset_index()
ser.to_csv(os.path.join(OUT, "infosiga_series_anuais.csv"), index=False, sep=";")
print(ser.to_string(index=False))

# turno (vítimas e óbitos de motociclistas, 2019 em diante, quando há vítimas não fatais na base)
m = pes[pes.moto & (pes.ano >= 2019)].merge(sin[["id_sinistro", "turno"]].drop_duplicates("id_sinistro"), on="id_sinistro", how="left")
tur = m.groupby(m.turno.str.strip().str.upper()).agg(vitimas=("vitima", "sum"), obitos=("fatal", "sum")).reset_index()
tur.to_csv(os.path.join(OUT, "infosiga_turno_moto.csv"), index=False, sep=";")
print(tur.to_string(index=False))

# corredores do ABC: sinistros com motocicleta por ano
sin["ano"] = sin.ano_sinistro.astype(int)
sin["qm"] = pd.to_numeric(sin.qtd_motocicleta, errors="coerce").fillna(0)
lg = sin.logradouro.fillna("").str.upper()
cor = {"Av. Lions (São Bernardo do Campo)": (sin.municipio.str.strip() == "SAO BERNARDO DO CAMPO") & lg.str.contains("LIONS"),
       "Av. Prestes Maia (Santo André)": (sin.municipio.str.strip() == "SANTO ANDRE") & lg.str.contains("PRESTES MAIA")}
rows = []
for nome, msk in cor.items():
    s = sin[msk & (sin.qm > 0) & (sin.ano >= 2019)].groupby("ano").id_sinistro.nunique()
    for a, v in s.items(): rows.append((nome, a, v))
cdf = pd.DataFrame(rows, columns=["corredor", "ano", "sinistros_com_moto"])
cdf.to_csv(os.path.join(OUT, "infosiga_corredores_abc.csv"), index=False, sep=";")
print(cdf.pivot(index="ano", columns="corredor", values="sinistros_com_moto").to_string())

# óbitos de motociclistas por município do sinistro no ABC (para a nota da Figura 15)
ABC7 = {"3513801": "DIADEMA", "3529401": "MAUA", "3543303": "RIBEIRAO PIRES", "3544103": "RIO GRANDE DA SERRA",
        "3547809": "SANTO ANDRE", "3548708": "SAO BERNARDO DO CAMPO", "3548807": "SAO CAETANO DO SUL"}
pa = pes[pes.moto & pes.fatal & pes.cod_ibge.str.strip().isin(ABC7)].copy()
pa["mun"] = pa.cod_ibge.str.strip().map(ABC7)
pa = pa.groupby(["mun", "ano"]).size().rename("obitos_moto").reset_index()
pa.to_csv(os.path.join(OUT, "infosiga_abc_obitos_moto.csv"), index=False, sep=";")
print(pa.groupby("ano").obitos_moto.sum().to_string())

# óbitos de motociclistas por município do sinistro e ano, todo o Estado (Mapa 7: taxa por frota)
pm = pes[pes.moto & pes.fatal].assign(cod_ibge=lambda d: d.cod_ibge.str.strip()).groupby(["cod_ibge", "ano"]).size().rename("obitos_moto").reset_index()
pm.to_csv(os.path.join(OUT, "infosiga_municipios_obitos_moto.csv"), index=False, sep=";")
