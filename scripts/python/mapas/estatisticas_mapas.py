"""Estatísticas espaciais citadas no texto (proximidade dos óbitos à Faixa Azul, setores, hexágonos, favelas)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mapas import *
O = pd.read_csv(PROC + "geo/obitos_moto_rmsp.csv.gz", sep=";", dtype={"id_sinistro": str, "cod_ibge": str})
O = O[(O.ano >= 2022) & (O.ano <= 2026)]
area = rm[rm.CD_MUN.isin(list(ABC) + [SPC])]
g = gpd.GeoDataFrame(O, geometry=gpd.points_from_xy(O.lon, O.lat), crs=4326).to_crs(CRS)
g = g[g.within(area.union_all())]; w = g.obitos_moto
fa = pontos_fa(); tot = w.sum(); r = {}
linhas = []
def out(s): print(s); linhas.append(s)
for d in (100, 250):
    b = gpd.GeoSeries(fa.geometry.buffer(d), crs=CRS).union_all(); r[d] = g.within(b)
    out(f"óbitos a até {d} m da FA: {int(w[r[d]].sum())} de {int(tot)} ({100*w[r[d]].sum()/tot:.1f}%)")
capm = g.within(rm[rm.CD_MUN == SPC].union_all())
out("capital %.1f%% | ABC %.1f%%" % (100*w[r[100] & capm].sum()/w[capm].sum(), 100*w[r[100] & ~capm].sum()/w[~capm].sum()))
for a in sorted(g.ano.unique()): out("%d: %.1f%%" % (a, 100*w[r[100] & (g.ano == a)].sum()/w[g.ano == a].sum()))
H = hexgrid(np.c_[g.geometry.x, g.geometry.y], w.values, 577.35); h5 = H[H.w >= 5]
b100 = gpd.GeoSeries(fa.geometry.buffer(100), crs=CRS).union_all()
out("hexágonos com 5 ou mais óbitos: %d (%.1f%% dos óbitos); sem Faixa Azul a 100 m: %d" % (len(h5), 100*h5.w.sum()/H.w.sum(), (~h5.intersects(b100)).sum()))
mz = gpd.GeoSeries(gpd.points_from_xy([-46.6339], [-23.5505]), crs=4326).to_crs(CRS).iloc[0]
cap = g[capm].copy(); dx = cap.geometry.x - mz.x; dy = cap.geometry.y - mz.y
cen = (dx.abs() <= 8000) & (dy.abs() <= 8000); ang = np.degrees(np.arctan2(dy, dx)) % 360
cap["setor"] = np.where(cen, "centro (16 km)", np.select([(ang >= 45) & (ang < 135), (ang >= 135) & (ang < 225), (ang >= 225) & (ang < 315)], ["norte", "oeste", "sul"], "leste"))
cap["fa"] = r[100][capm]
for k, d_ in cap.groupby("setor"): out("setor %s: %d óbitos, %.1f%% a até 100 m da FA" % (k, d_.obitos_moto.sum(), 100*d_[d_.fa].obitos_moto.sum()/d_.obitos_moto.sum()))
F = gpd.read_file(GEO + "fcu_rmsp.gpkg").to_crs(CRS); A = area.union_all(); Fa = F[F.intersects(A)]
for d in (250, 500):
    bf = Fa.geometry.buffer(d).union_all().intersection(A); m = g.within(bf)
    out(f"favelas a {d} m: {100*bf.area/A.area:.1f}% da área, {100*w[m].sum()/tot:.1f}% dos óbitos ({int(w[m].sum())})")
    if d == 250:
        out("pontos da FA a até 250 m de favela: %.1f%%" % (100*fa.within(bf).mean()))
        both = m & r[100]; out("desses óbitos, a até 100 m de FA: %d (%.1f%%)" % (w[both].sum(), 100*w[both].sum()/w[m].sum()))
open(os.path.join(RAIZ, "outputs", "validacao", "estatisticas_mapas.txt"), "w", encoding="utf8").write("\n".join(linhas) + "\n")
