"""estatisticas_espaciais.py: estatísticas espaciais citadas no texto.

Proximidade dos óbitos de motociclistas à Faixa Azul, distribuição por setor da capital, fases de implantação,
corredores do ABC, hexágonos críticos e densidade de kernel, favelas e comunidades urbanas, e taxas municipais
de óbitos por frota na RMSP. Grava outputs/validacao/estatisticas_mapas.json e estatisticas_mapas.txt e a tabela
municipal em outputs/tabelas/tabela_municipios_rmsp.csv.
"""
import json
from geo_base import *

D = dados(); g, go, H, fa, b100 = D["g"], D["go"], D["H"], D["fa"], D["b100"]
w = g.obitos_moto; tot = w.sum(); ESTAT = {}; linhas = []
def out(s): print(s); linhas.append(s)

# ---------------------------------------------------------------- proximidade à Faixa Azul (2022 a 2026)
r = {}
for d in (100, 250):
    b = gpd.GeoSeries(fa.geometry.buffer(d), crs=CRS).union_all(); r[d] = g.within(b)
    out(f"óbitos a até {d} m da FA: {int(w[r[d]].sum())} de {int(tot)} ({100*w[r[d]].sum()/tot:.1f}%)")
capm = g.within(CAPITAL_U)
out("capital %.1f%% | ABC %.1f%%" % (100*w[r[100] & capm].sum()/w[capm].sum(), 100*w[r[100] & ~capm].sum()/w[~capm].sum()))
for a in sorted(g.ano.unique()): out("%d: %.1f%%" % (a, 100*w[r[100] & (g.ano == a)].sum()/w[g.ano == a].sum()))
h5 = H[H.w >= 5]
out("hexágonos com 5 ou mais óbitos: %d (%.1f%% dos óbitos); sem Faixa Azul a 100 m: %d" % (len(h5), 100*h5.w.sum()/H.w.sum(), (~h5.intersects(b100)).sum()))
cap = g[capm].copy()
cap["setor"] = [setor(x, y) for x, y in zip(cap.geometry.x, cap.geometry.y)]; cap["setor"] = cap.setor.replace({"centro": "centro (16 km)"})
cap["fa"] = r[100][capm]
for k, d_ in cap.groupby("setor"): out("setor %s: %d óbitos, %.1f%% a até 100 m da FA" % (k, d_.obitos_moto.sum(), 100*d_[d_.fa].obitos_moto.sum()/d_.obitos_moto.sum()))
F = gpd.read_file(GEO + "fcu_rmsp.gpkg").to_crs(CRS); Fa = F[F.intersects(AREA_U)]
for d in (250, 500):
    bf = Fa.geometry.buffer(d).union_all().intersection(AREA_U); m = g.within(bf)
    out(f"favelas a {d} m: {100*bf.area/AREA_U.area:.1f}% da área, {100*w[m].sum()/tot:.1f}% dos óbitos ({int(w[m].sum())})")
    if d == 250:
        out("pontos da FA a até 250 m de favela: %.1f%%" % (100*fa.within(bf).mean()))
        both = m & r[100]; out("desses óbitos, a até 100 m de FA: %d (%.1f%%)" % (w[both].sum(), 100*w[both].sum()/w[m].sum()))

# ---------------------------------------------------------------- fases de implantação por setor da capital
st = {}
for i, (nome, _) in enumerate(FASES[:4]):
    f = fa[fa.fase == i]; s = pd.Series([setor(x, y) for x, y in zip(f.geometry.x, f.geometry.y)]).value_counts(normalize=True)
    st[nome] = {k: round(100 * v, 1) for k, v in s.items()}
ESTAT["mapa02_setores_por_fase"] = st

# ---------------------------------------------------------------- corredores do ABC (2019 a 2026, faixa de 100 m)
abcfa = fa[fa.fase == 4]
S = pd.read_csv(PROC + "geo/sinistros_rmsp.csv.gz", sep=";", dtype={"id_sinistro": str, "cod_ibge": str})
S = S[(S.ano >= 2019) & (S.moto == True)]
gs = gpd.GeoDataFrame(S, geometry=gpd.points_from_xy(S.lon, S.lat), crs=4326).to_crs(CRS)
gs = gs[gs.within(box(*abcfa.total_bounds).buffer(1000))]
ob = go[go.ano >= 2019]; st = {}
for via, f in abcfa.groupby("via"):
    buf = gpd.GeoSeries(f.geometry.buffer(100), crs=CRS).union_all()
    st[via] = {"obitos_2019_2026_100m": int(ob[ob.within(buf)].obitos_moto.sum()), "sinistros_moto_2019_2026_100m": int(gs.within(buf).sum())}
ESTAT["mapa03_corredores"] = st

# ---------------------------------------------------------------- hexágonos críticos e kernel
Z, _ = kernel()
crit = H[H.w >= 5]; sem = crit[~crit.com_fa]
c = np.c_[sem.geometry.centroid.x, sem.geometry.centroid.y]
melhor = busca_janela(c, np.ones(len(c)), 7000, 9800); ez = janela(*melhor, 15000)
st = pd.Series([setor(p.x, p.y) if CAPITAL_U.contains(p) else "ABC" for p in sem.geometry.centroid]).value_counts()
ESTAT["mapa05"] = {"criticos": int(len(crit)), "criticos_sem_fa": int(len(sem)), "sem_fa_por_setor": {k: int(v) for k, v in st.items()},
                   "sem_fa_na_ampliacao": int(sum(1 for p in sem.geometry.centroid if box(*ez).contains(p))),
                   "obitos_em_criticos_sem_fa": int(sem.w.sum()), "densidade_max_p995": round(float(np.percentile(Z[Z > 0], 99.5)), 2),
                   "ampliacao_setor": setor(*melhor), "ampliacao_municipio": rm[rm.contains(Point(melhor))].NM_MUN.tolist()}

# ---------------------------------------------------------------- favelas: recorte de maior concentração
Fz = F[F.intersects(box(*AREA_U.bounds).buffer(5000))]; b250 = Fz.geometry.buffer(250).union_all()
perto = g[g.within(b250)]
melhor = busca_janela(np.c_[perto.geometry.x, perto.geometry.y], perto.obitos_moto.values, 6000, 8400); ez = janela(*melhor, 12500)
dentro = g[g.within(box(*ez))]; dentro_f = dentro[dentro.within(b250)]
ESTAT["mapa06"] = {"ampliacao_obitos": int(dentro.obitos_moto.sum()), "ampliacao_obitos_250m_favela": int(dentro_f.obitos_moto.sum()),
                   "ampliacao_obitos_100m_fa": int(dentro[dentro.within(b100)].obitos_moto.sum()),
                   "ampliacao_setor": setor(*melhor), "ampliacao_municipio": rm[rm.contains(Point(melhor))].NM_MUN.tolist()}

# ---------------------------------------------------------------- taxas municipais na RMSP (2022 a 2025)
from scipy import stats
t = tab_municipal(); cp = t[t.CD_MUN == SPC].iloc[0]; a = t[t.CD_MUN.isin(ABC)]; dm = t[~t.CD_MUN.isin(list(ABC) + [SPC])]
taxa = lambda x: round(10000 * x.obitos_22_25.sum() / 4 / x.moto.sum(), 2)
ESTAT["mapa08"] = {"rmsp": taxa(t), "capital": round(cp.taxa_frota, 2), "abc": taxa(a), "demais": taxa(dm),
                   "abc_municipios": {x.NM_MUN: round(x.taxa_frota, 2) for x in a.itertuples()},
                   "maiores": {x.NM_MUN: round(x.taxa_frota, 2) for x in t.nlargest(5, "taxa_frota").itertuples()},
                   "menores": {x.NM_MUN: round(x.taxa_frota, 2) for x in t.nsmallest(5, "taxa_frota").itertuples()},
                   "spearman_taxa_ear": [round(v, 3) for v in stats.spearmanr(t.taxa_frota, t.pct_ear)],
                   "spearman_taxa_renda": [round(v, 3) for v in stats.spearmanr(t.taxa_frota, t.renda22)],
                   "spearman_taxa_frota_pct": [round(v, 3) for v in stats.spearmanr(t.taxa_frota, t.frota_pct)],
                   "obitos_22_25_rmsp": int(t.obitos_22_25.sum())}
TAB = os.path.join(RAIZ, "outputs", "tabelas"); os.makedirs(TAB, exist_ok=True)
t.drop(columns=["geometry"]).to_csv(os.path.join(TAB, "tabela_municipios_rmsp.csv"), sep=";", decimal=",", index=False)

json.dump(ESTAT, open(VALID + "estatisticas_mapas.json", "w"), indent=1, ensure_ascii=False)
open(VALID + "estatisticas_mapas.txt", "w", encoding="utf8").write("\n".join(linhas) + "\n")
print("ok")
