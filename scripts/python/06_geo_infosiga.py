"""06_geo_infosiga.py: prepara as bases georreferenciadas dos mapas a partir dos microdados do Infosiga.
Saídas: data/processed/geo/obitos_moto_rmsp.csv.gz (um registro por sinistro com óbito de motociclista e coordenada)
e data/processed/geo/sinistros_rmsp.csv.gz (sinistros da RMSP com coordenada e logradouro normalizado)."""
import glob, os, unicodedata
import pandas as pd
from config import RAW, PROC
RM = ['3503901','3505708','3506607','3509007','3509205','3510609','3513009','3513801','3515004','3515103','3515707',
      '3516309','3516408','3518305','3518800','3522208','3522505','3523107','3525003','3526209','3528502','3529401',
      '3530607','3534401','3539103','3539806','3543303','3544103','3545001','3546801','3547304','3547809','3548708',
      '3548807','3549953','3550308','3552502','3552809','3556453']
D = os.environ.get("INFOSIGA_DIR", os.path.join(RAW, "infosiga")); G = os.path.join(PROC, "geo"); os.makedirs(G, exist_ok=True)
kw = dict(sep=";", encoding="latin1", dtype=str, low_memory=False)
norm = lambda s: unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().upper().strip()
sin = pd.concat([pd.read_csv(f, usecols=["id_sinistro", "tipo_registro", "ano_sinistro", "logradouro", "latitude", "longitude", "cod_ibge", "qtd_motocicleta"], **kw)
                 for f in sorted(glob.glob(os.path.join(D, "sinistros_*.csv*")))])
sin = sin[sin.cod_ibge.str.strip().isin(RM)].copy()
for a, b in (("latitude", "lat"), ("longitude", "lon")):
    sin[b] = pd.to_numeric(sin[a].str.replace(",", "."), errors="coerce")
sin = sin[sin.lat.between(-24.2, -23.0) & sin.lon.between(-47.3, -45.6)]
sin["ano"] = sin.ano_sinistro.astype(int)
pes = pd.concat([pd.read_csv(f, usecols=["id_sinistro", "modo_transporte_vitima", "gravidade_lesao"], **kw) for f in sorted(glob.glob(os.path.join(D, "pessoas_*.csv*")))])
ob = pes[(pes.gravidade_lesao.str.strip() == "FATAL") & (pes.modo_transporte_vitima.str.strip() == "MOTOCICLETA")].groupby("id_sinistro").size().rename("obitos_moto")
o = sin.merge(ob, left_on="id_sinistro", right_index=True)
o.to_csv(os.path.join(G, "obitos_moto_rmsp.csv.gz"), index=False, sep=";")
s = sin[["id_sinistro", "ano", "cod_ibge", "lat", "lon", "tipo_registro"]].copy()
s["log"] = sin.logradouro.map(norm); s["moto"] = pd.to_numeric(sin.qtd_motocicleta, errors="coerce").fillna(0) > 0
s.to_csv(os.path.join(G, "sinistros_rmsp.csv.gz"), index=False, sep=";")
print("óbitos de motociclistas georreferenciados:", len(o), "sinistros:", o.obitos_moto.sum(), "| sinistros RMSP com coordenada:", len(s))
