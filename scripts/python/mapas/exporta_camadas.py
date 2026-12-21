"""exporta_camadas.py: grava em qgis/camadas as camadas da série cartográfica como shapefiles (SIRGAS 2000 / UTM 23S),
com as mesmas seleções, classes e pontos de rótulo de mapas.py. Rode depois de mapas.py (que grava a superfície de
densidade em GeoTIFF e as extensões de cada quadro em qgis/extensoes_mapas.json) e antes de projeto_qgis.py.
"""
import os, sys, warnings
warnings.filterwarnings("ignore")
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import numpy as np, pandas as pd, geopandas as gpd
from shapely.geometry import box
import mapas as M

C = os.path.join(M.RAIZ, "qgis", "camadas"); os.makedirs(C, exist_ok=True)
for f in os.listdir(C):
    if not f.endswith(".tif"): os.remove(os.path.join(C, f))

def grava(gdf, nome):
    gdf.to_crs(M.CRS).to_file(os.path.join(C, nome + ".shp"), driver="ESRI Shapefile", encoding="utf-8")
    print(f"{nome:<34} {len(gdf):>7} feições")

bb = box(*M.EXT_RM).buffer(20000)
t = M.tab_municipal()
t["grupo"] = np.where(t.CD_MUN.isin(M.ABC), "ABC", np.where(t.CD_MUN == M.SPC, "Capital", "RMSP"))
for col, cortes, nome in (("frota_pct", [12, 15, 18, 21], "cl_frota"), ("pct_ear", [34, 38, 42, 46], "cl_ear"),
                          ("renda22", [2500, 3000, 3500, 4500], "cl_renda"), ("taxa_frota", [1.5, 2.5, 3.5, 4.5], "cl_taxa")):
    t[nome] = np.digitize(t[col], cortes)
br1 = lambda v: f"{v:.1f}".replace(".", ",")
t["txt_frota"] = t.frota_pct.map(br1); t["txt_ear"] = t.pct_ear.map(br1); t["txt_taxa"] = t.taxa_frota.map(br1)
t["txt_renda"] = t.renda22.map(lambda v: f"{v/1000:.1f}".replace(".", ",") + " mil")
cols = ["CD_MUN", "NM_MUN", "grupo", "frota_pct", "pct_catA", "pct_ear", "renda22", "moto", "obitos_22_25", "taxa_frota",
        "cl_frota", "cl_ear", "cl_renda", "cl_taxa", "txt_frota", "txt_ear", "txt_taxa", "txt_renda"]
mun = t[cols + ["geometry"]].rename(columns={"obitos_22_25": "ob_22_25", "taxa_frota": "taxa"})
grava(mun, "municipios_rmsp")
r = mun.copy(); r["geometry"] = r.geometry.representative_point(); grava(r, "rotulos_municipios")
grava(M.viz[M.viz.intersects(bb)][["CD_MUN", "NM_MUN", "geometry"]], "municipios_entorno")
grava(M.mun[["CD_MUN", "NM_MUN", "geometry"]], "municipios_estado_sp")
grava(M.rm.dissolve()[["geometry"]].assign(nome="RMSP"), "limite_rmsp")
grava(M.abc_lim[["geometry"]].assign(nome="ABC Paulista"), "limite_abc")
grava(M.area.dissolve()[["geometry"]].assign(nome="Capital e ABC"), "area_capital_abc")
for nm, g in (("ferrovias", M.fer), ("rodovias_estaduais", M.rodest), ("rodovias_federais", M.rodfed)):
    grava(g[g.intersects(bb)].clip(bb)[["geometry"]], nm)

D = M.dados()
grava(D["g"][["id_sinistro", "ano", "cod_ibge", "obitos_moto", "geometry"]].rename(columns={"id_sinistro": "id_sinist", "obitos_moto": "obitos"}), "obitos_moto_2022_2026")
grava(D["go"][D["go"].ano >= 2019][["id_sinistro", "ano", "cod_ibge", "obitos_moto", "geometry"]].rename(columns={"id_sinistro": "id_sinist", "obitos_moto": "obitos"}), "obitos_moto_2019_2026")
H = D["H"].rename(columns={"w": "obitos"}); H["critico"] = (H.obitos >= 5).astype(int); H["com_fa"] = H.com_fa.astype(int)
grava(H, "hexagonos_obitos_1km")
fa = D["fa"].copy(); fa["fase_nome"] = fa.fase.map({i: n for i, (n, _, _) in enumerate(M.FASES)})
grava(fa[["via", "ano", "cod_ibge", "fase", "fase_nome", "geometry"]], "faixa_azul_tracado_pontos")
S = pd.read_csv(M.PROC + "geo/sinistros_rmsp.csv.gz", sep=";", dtype={"id_sinistro": str, "cod_ibge": str})
S = S[(S.ano >= 2019) & (S.moto == True) & S.cod_ibge.isin(list(M.ABC) + [M.SPC])]
gs = gpd.GeoDataFrame(S, geometry=gpd.points_from_xy(S.lon, S.lat), crs=4326).to_crs(M.CRS)
ext3 = M.EXTENSOES.get("mapa03") or __import__("json").load(open(os.path.join(M.RAIZ, "qgis", "extensoes_mapas.json")))["mapa03"]
gs = gs[gs.within(box(*ext3["ampliacao"]).buffer(2000))]
grava(gs[["id_sinistro", "ano", "cod_ibge", "geometry"]].rename(columns={"id_sinistro": "id_sinist"}), "sinistros_moto_abc_2019_2026")
F = gpd.read_file(M.GEO + "fcu_rmsp.gpkg").to_crs(M.CRS); F = F[F.intersects(box(*M.AREA_U.bounds).buffer(5000))]
grava(F[[c for c in F.columns if c != "geometry"][:6] + ["geometry"]], "favelas_comunidades_2022")
mz = gpd.GeoDataFrame({"nome": ["Marco zero"]}, geometry=[__import__("shapely").geometry.Point(*M.MZ)], crs=M.CRS)
grava(mz, "marco_zero")
grava(gpd.GeoDataFrame({"nome": ["Setor central (16 km)"]}, geometry=[box(M.MZ[0] - 8000, M.MZ[1] - 8000, M.MZ[0] + 8000, M.MZ[1] + 8000)], crs=M.CRS), "setor_central_16km")
