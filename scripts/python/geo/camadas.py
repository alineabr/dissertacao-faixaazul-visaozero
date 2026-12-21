"""camadas.py: grava em data/processed/camadas as bases espaciais da pesquisa (SIRGAS 2000 / UTM 23S).

Shapefiles dos municípios com os indicadores da tabela municipal, limites, sistema viário de referência,
óbitos de motociclistas, hexágonos de 1 km, traçado aproximado da Faixa Azul por fase, sinistros com motocicleta
nos corredores do ABC, favelas e comunidades urbanas, marco zero e setor central; densidade de kernel em GeoTIFF.
"""
from geo_base import *

C = os.path.join(PROC, "camadas"); os.makedirs(C, exist_ok=True)
for f in os.listdir(C): os.remove(os.path.join(C, f))

def grava(gdf, nome):
    gdf.to_crs(CRS).to_file(os.path.join(C, nome + ".shp"), driver="ESRI Shapefile", encoding="utf-8")
    print(f"{nome:<34} {len(gdf):>7} feições")

bb = box(*EXT_RM).buffer(20000)
t = tab_municipal()
t["grupo"] = np.where(t.CD_MUN.isin(ABC), "ABC", np.where(t.CD_MUN == SPC, "Capital", "RMSP"))
cols = ["CD_MUN", "NM_MUN", "grupo", "frota_pct", "pct_catA", "pct_ear", "renda22", "moto", "obitos_22_25", "taxa_frota"]
grava(t[cols + ["geometry"]].rename(columns={"obitos_22_25": "ob_22_25", "taxa_frota": "taxa"}), "municipios_rmsp")
grava(viz[viz.intersects(bb)][["CD_MUN", "NM_MUN", "geometry"]], "municipios_entorno")
grava(mun[["CD_MUN", "NM_MUN", "geometry"]], "municipios_estado_sp")
grava(rm.dissolve()[["geometry"]].assign(nome="RMSP"), "limite_rmsp")
grava(abc_lim[["geometry"]].assign(nome="ABC Paulista"), "limite_abc")
grava(area.dissolve()[["geometry"]].assign(nome="Capital e ABC"), "area_capital_abc")
for nm, gg in (("ferrovias", fer), ("rodovias_estaduais", rodest), ("rodovias_federais", rodfed)):
    grava(gg[gg.intersects(bb)].clip(bb)[["geometry"]], nm)

D = dados()
grava(D["g"][["id_sinistro", "ano", "cod_ibge", "obitos_moto", "geometry"]].rename(columns={"id_sinistro": "id_sinist", "obitos_moto": "obitos"}), "obitos_moto_2022_2026")
grava(D["go"][D["go"].ano >= 2019][["id_sinistro", "ano", "cod_ibge", "obitos_moto", "geometry"]].rename(columns={"id_sinistro": "id_sinist", "obitos_moto": "obitos"}), "obitos_moto_2019_2026")
H = D["H"].rename(columns={"w": "obitos"}); H["critico"] = (H.obitos >= 5).astype(int); H["com_fa"] = H.com_fa.astype(int)
grava(H, "hexagonos_obitos_1km")
fa = D["fa"].copy(); fa["fase_nome"] = fa.fase.map({i: n for i, (n, _) in enumerate(FASES)})
grava(fa[["via", "ano", "cod_ibge", "fase", "fase_nome", "geometry"]], "faixa_azul_tracado_pontos")
abcfa = fa[fa.fase == 4]
S = pd.read_csv(PROC + "geo/sinistros_rmsp.csv.gz", sep=";", dtype={"id_sinistro": str, "cod_ibge": str})
S = S[(S.ano >= 2019) & (S.moto == True) & S.cod_ibge.isin(list(ABC) + [SPC])]
gs = gpd.GeoDataFrame(S, geometry=gpd.points_from_xy(S.lon, S.lat), crs=4326).to_crs(CRS)
grava(gs[gs.within(box(*abcfa.total_bounds).buffer(5000))][["id_sinistro", "ano", "cod_ibge", "geometry"]].rename(columns={"id_sinistro": "id_sinist"}), "sinistros_moto_abc_2019_2026")
F = gpd.read_file(GEO + "fcu_rmsp.gpkg").to_crs(CRS); F = F[F.intersects(box(*AREA_U.bounds).buffer(5000))]
grava(F[[c for c in F.columns if c != "geometry"][:6] + ["geometry"]], "favelas_comunidades_2022")
grava(gpd.GeoDataFrame({"nome": ["Marco zero"]}, geometry=[Point(*MZ)], crs=CRS), "marco_zero")
grava(gpd.GeoDataFrame({"nome": ["Setor central (16 km)"]}, geometry=[box(MZ[0] - 8000, MZ[1] - 8000, MZ[0] + 8000, MZ[1] + 8000)], crs=CRS), "setor_central_16km")

import rasterio; from rasterio.transform import from_origin
Z, (x0, y0, x1, y1) = kernel()
with rasterio.open(os.path.join(C, "kernel_obitos_moto_2022_2026.tif"), "w", driver="GTiff", height=Z.shape[0], width=Z.shape[1], count=1,
                   dtype="float32", crs="EPSG:31983", transform=from_origin(x0, y1, CEL, CEL), nodata=0) as dst:
    dst.write(Z.astype("float32"), 1)
print("kernel_obitos_moto_2022_2026.tif")
