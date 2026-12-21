"""mapas.py: série cartográfica da dissertação (oito mapas e dois complementares).

Mapas com área de estudo na capital e no ABC seguem o modelo de visão geral à esquerda e ampliação à direita;
os mapas metropolitanos trazem a ampliação do ABC (ou o mapa de localização) em quadro embutido.

    python mapas.py            # todos os mapas
    python mapas.py m4 m6      # só os indicados
As estatísticas citadas no texto vão para outputs/validacao/estatisticas_mapas.json e as extensões de cada quadro
para qgis/extensoes_mapas.json (usadas pelo projeto QGIS).
"""
import json, os, re, sys, unicodedata, warnings
warnings.filterwarnings("ignore")
AQUI = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
sys.path.insert(0, AQUI)
RAIZ = os.path.abspath(os.path.join(AQUI, "..", "..", ".."))
import numpy as np, pandas as pd, geopandas as gpd
from shapely.geometry import Polygon, box, Point
from estilo_cotia import *

GEO = os.path.join(RAIZ, "data", "raw", "geo") + os.sep
PROC = os.path.join(RAIZ, "data", "processed") + os.sep
OUT = os.path.join(RAIZ, "outputs", "mapas") + os.sep
QG = os.path.join(RAIZ, "qgis") + os.sep
os.makedirs(OUT + "vetor", exist_ok=True); os.makedirs(QG, exist_ok=True)

RM = ['3503901','3505708','3506607','3509007','3509205','3510609','3513009','3513801','3515004','3515103','3515707',
      '3516309','3516408','3518305','3518800','3522208','3522505','3523107','3525003','3526209','3528502','3529401',
      '3530607','3534401','3539103','3539806','3543303','3544103','3545001','3546801','3547304','3547809','3548708',
      '3548807','3549953','3550308','3552502','3552809','3556453']
ABC = {'3547809': 'Santo André', '3548708': 'São Bernardo do Campo', '3548807': 'São Caetano do Sul',
       '3513801': 'Diadema', '3529401': 'Mauá', '3543303': 'Ribeirão Pires', '3544103': 'Rio Grande da Serra'}
SPC = '3550308'
MARCO_ZERO = (-46.6339, -23.5505)
norm = lambda s: unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().upper().strip()

mun = gpd.read_file(GEO + "ibge/SP_Municipios_2022.shp", encoding="utf-8").to_crs(CRS)
rm = mun[mun.CD_MUN.isin(RM)].copy(); assert len(rm) == 39
rm["key"] = rm.NM_MUN.map(norm).str.replace("-", " ")
viz = mun[~mun.CD_MUN.isin(RM)]
fer = gpd.read_file(GEO + "geoseade/IN_LO_ferrovia.shp").to_crs(CRS)
rodest = gpd.read_file(GEO + "geoseade/IN_LO_rodest4.shp").to_crs(CRS)
rodfed = gpd.read_file(GEO + "geoseade/IN_LO_rodofed2.shp").to_crs(CRS)
area = rm[rm.CD_MUN.isin(list(ABC) + [SPC])]
AREA_U = area.union_all()
abc_lim = rm[rm.CD_MUN.isin(ABC)].dissolve()
EXT_RM = tuple(rm.total_bounds + np.array([-6000, -4000, 6000, 4000]))
_mz = gpd.GeoSeries([Point(*MARCO_ZERO)], crs=4326).to_crs(CRS).iloc[0]; MZ = (_mz.x, _mz.y)
EXTENSOES, ESTAT, PARAM = {}, {}, {}


def salvar(fig, nome):
    fig.savefig(OUT + nome, dpi=300); fig.savefig(OUT + "vetor/" + nome[:-4] + ".pdf"); plt.close(fig)


# ---------------------------------------------------------------------- camadas de base
def base(ax, ext, mun_fc=MUN, realce_capital=False, area_estudo=False):
    bb = box(*ext).buffer(5000)
    viz[viz.intersects(bb)].plot(ax=ax, fc="#E9E7E3", ec="white", lw=0.5, zorder=1)
    rm.plot(ax=ax, fc=mun_fc, ec=BORDA, lw=0.9, zorder=2)
    if realce_capital: rm[rm.CD_MUN == SPC].plot(ax=ax, fc=CAPITAL, ec=BORDA, lw=0.9, zorder=2)
    if area_estudo: area.plot(ax=ax, fc="#FBF8F4", ec="none", zorder=2)
    return enquadrar(ax, ext)


def vias(ax, ext, ferro=True, fino=False):
    bb = box(*ext).buffer(3000); k = 0.7 if fino else 1.0
    rodest[rodest.intersects(bb)].plot(ax=ax, color="#FFFFFF", lw=0.45 * k, alpha=0.9, zorder=5)
    r = rodfed[rodfed.intersects(bb)]
    r.plot(ax=ax, color="#A9A49C", lw=1.7 * k, zorder=6); r.plot(ax=ax, color="white", lw=0.9 * k, zorder=6)
    if ferro:
        f = fer[fer.intersects(bb)]
        f.plot(ax=ax, color="#6E6259", lw=1.5 * k, zorder=7); f.plot(ax=ax, color="white", lw=0.6 * k, linestyle="--", zorder=7)


def limites(ax, abc_cor="#444444", abc_lw=1.1, municipais=True):
    if municipais: rm.boundary.plot(ax=ax, color="#8A847C", lw=0.6, zorder=8)
    abc_lim.boundary.plot(ax=ax, color=abc_cor, lw=abc_lw, zorder=8)


def legenda_base(L, ferro=True):
    L.item("Rodovias federais", "linha", fc="white", casing="#A9A49C", lw=0.8)
    L.item("Rodovias estaduais", "linha", fc="white", casing="#D8D5CF", lw=0.45)
    if ferro: L.item("Ferrovias", "linha", fc="#6E6259", lw=1.3)


def rotular(ax, gdf, campo="NM_MUN", size=5.0, cor="#555555", ext=None, **kw):
    """Rótulo no ponto representativo; numa ampliação, no ponto representativo da parte visível do município."""
    for _, r in gdf.iterrows():
        geo = r.geometry
        if ext:
            geo = geo.intersection(box(ext[0] + 0.06 * (ext[2] - ext[0]), ext[1] + 0.06 * (ext[3] - ext[1]),
                                       ext[2] - 0.06 * (ext[2] - ext[0]), ext[3] - 0.08 * (ext[3] - ext[1])))
            if geo.is_empty or geo.area < 1e6: continue
        p = geo.representative_point()
        rotulo(ax, p.x, p.y, r[campo], size=size, cor=cor, zorder=12, clip_on=True, **kw)


def registra(nome, **quadros):
    EXTENSOES[nome] = {k: [float(v) for v in e] for k, e in quadros.items()}


# ---------------------------------------------------------------------- dados
def hexgrid(xy, w, size):
    x, y = xy[:, 0], xy[:, 1]
    q = (np.sqrt(3) / 3 * x - y / 3) / size; r = (2 / 3 * y) / size
    xc, zc = q, r; yc = -xc - zc
    rx, ry, rz = np.round(xc), np.round(yc), np.round(zc)
    dx, dy, dz = abs(rx - xc), abs(ry - yc), abs(rz - zc)
    m1_ = (dx > dy) & (dx > dz); rx[m1_] = -ry[m1_] - rz[m1_]
    m2_ = ~m1_ & (dy > dz); ry[m2_] = -rx[m2_] - rz[m2_]
    rz[~m1_ & ~m2_] = -rx[~m1_ & ~m2_] - ry[~m1_ & ~m2_]
    df = pd.DataFrame({"q": rx.astype(int), "r": rz.astype(int), "w": w}).groupby(["q", "r"]).w.sum().reset_index()
    cx = size * np.sqrt(3) * (df.q + df.r / 2); cy = size * 1.5 * df.r
    ang = np.deg2rad(np.arange(6) * 60 + 30)
    geoms = [Polygon(np.c_[a + size * np.cos(ang), b + size * np.sin(ang)]) for a, b in zip(cx, cy)]
    return gpd.GeoDataFrame(df, geometry=geoms, crs=CRS)


def pontos_fa():
    from fa_vias import FA_SP, FA_ABC
    from scipy.spatial import cKDTree
    S = pd.read_csv(PROC + "geo/sinistros_rmsp.csv.gz", sep=";", dtype={"id_sinistro": str, "cod_ibge": str, "log": str}).fillna({"log": ""})
    S = S[S.ano >= 2019]
    sel = []
    sp = S[S.cod_ibge == SPC]
    for k, p in FA_SP.items(): sel.append(sp[sp.log.str.contains(p, regex=True)].assign(via=k))
    for c, (k, p) in FA_ABC.items(): sel.append(S[(S.cod_ibge == c) & S.log.str.contains(p, regex=True)].assign(via=k))
    P = pd.concat(sel); P = P[~P.log.str.contains("GUILHERME DUMONT")]
    g = gpd.GeoDataFrame(P, geometry=gpd.points_from_xy(P.lon, P.lat), crs=4326).to_crs(CRS)
    keep = []
    for v, gg in g.groupby("via"):
        xy = np.c_[gg.geometry.x, gg.geometry.y]
        if len(xy) < 5: continue
        n = cKDTree(xy).query_ball_point(xy, 300, return_length=True)
        keep.append(gg[n >= 4])
    return pd.concat(keep)


FASES = [("Piloto e 1ª expansão (2022)", "#0B2A4A", ["23 de Maio", "Bandeirantes", "Afonso D'Escragnolle Taunay"]),
         ("2ª expansão (set. a dez. 2023)", "#2F6DB5", ["Prestes Maia (Norte-Sul)", "Tiradentes", "Santos Dumont", "Rubem Berta", "Moreira Guimarães",
                                                        "Sumaré", "Paulo VI", "Nações Unidas", "Miguel Yunes", "Faria Lima", "Zaki Narchi",
                                                        "Luiz Dumont Villares", "Jacu Pêssego", "Avenida do Estado"]),
         ("3ª expansão (mar. a jul. 2024)", "#1A9A8B", ["Washington Luís", "Gastão Vidigal", "Braz Leme", "Eliseu de Almeida", "Tancredo Neves",
                                                         "Complexo Maria Maluf", "Anhaia Mello", "Elevado João Goulart", "Cursino", "Aricanduva",
                                                         "Salim Farah Maluf", "Carvalho Pinto", "Calim Eid", "Dom Hélder Câmara", "Inajar de Souza"]),
         ("4ª expansão (set. e out. 2024)", "#E8822A", ["Teotônio Vilela", "Escola Politécnica", "Abraão de Morais", "Ricardo Jafet"]),
         ("ABC Paulista (Santo André e São Bernardo)", ROXO, ["Prestes Maia (Santo André)", "Lions (São Bernardo do Campo)"])]
FASE_DE = {v: i for i, (_, _, vs) in enumerate(FASES) for v in vs}


def setor(x, y):
    dx, dy = x - MZ[0], y - MZ[1]
    if abs(dx) <= 8000 and abs(dy) <= 8000: return "centro"
    a = np.degrees(np.arctan2(dy, dx)) % 360
    return "norte" if 45 <= a < 135 else "oeste" if 135 <= a < 225 else "sul" if 225 <= a < 315 else "leste"


_cache = {}
def dados():
    if _cache: return _cache
    O = pd.read_csv(PROC + "geo/obitos_moto_rmsp.csv.gz", sep=";", dtype={"id_sinistro": str, "cod_ibge": str})
    go = gpd.GeoDataFrame(O, geometry=gpd.points_from_xy(O.lon, O.lat), crs=4326).to_crs(CRS)
    go = go[go.within(AREA_U)]
    g = go[(go.ano >= 2022) & (go.ano <= 2026)]
    H = hexgrid(np.c_[g.geometry.x, g.geometry.y], g.obitos_moto.values, 577.35)
    H["classe"] = np.digitize(H.w, [2, 3, 5])
    fa = pontos_fa(); fa["fase"] = fa.via.map(FASE_DE)
    b100 = gpd.GeoSeries(fa.geometry.buffer(100), crs=CRS).union_all()
    H["com_fa"] = H.intersects(b100)
    _cache.update(go=go, g=g, H=H, fa=fa, b100=b100)
    return _cache


def tab_municipal():
    fr = pd.read_csv(PROC + "detran_municipios_sp.csv", sep=";").rename(columns={"mun": "key"})[["key", "frota_pct", "moto"]]
    fr["key"] = fr.key.str.replace("-", " ")
    hb = pd.read_csv(os.path.join(RAIZ, "data", "raw", "detran", "detran_condutores_habilitados_municipios_202610.csv"), sep=";")[["mun", "pct_catA", "pct_ear"]].rename(columns={"mun": "key"})
    hb["key"] = hb.key.str.replace("-", " ")
    rr = pd.read_csv(os.path.join(RAIZ, "data", "raw", "censo", "Agregados_por_municipios_renda_responsavel_BR.csv"), sep=";", dtype=str, encoding="latin1")
    rr["renda22"] = pd.to_numeric(rr.V06004.str.replace(",", "."))
    ob = pd.read_csv(PROC + "infosiga_municipios_obitos_moto.csv", sep=";", dtype={"cod_ibge": str})
    ob = ob[(ob.ano >= 2022) & (ob.ano <= 2025)].groupby("cod_ibge").obitos_moto.sum().rename("obitos_22_25")
    t = rm.merge(fr, on="key", how="left").merge(hb, on="key", how="left").merge(rr[["CD_MUN", "renda22"]], on="CD_MUN", how="left")
    t = t.merge(ob, left_on="CD_MUN", right_index=True, how="left").fillna({"obitos_22_25": 0})
    t["taxa_frota"] = 10000 * (t.obitos_22_25 / 4) / t.moto        # óbitos por ano por 10 mil motocicletas
    assert t[["frota_pct", "pct_ear", "renda22", "moto"]].notna().all().all()
    return t


# ---------------------------------------------------------------------- Mapa 1: localização
def m1():
    fig, ax, leg, esc, cred = moldura("Localização do ABC Paulista na Região Metropolitana de São Paulo")
    ext = base(ax, EXT_RM, realce_capital=True)
    rm[rm.CD_MUN.isin(ABC)].plot(ax=ax, fc=NAVY, ec="white", lw=0.9, zorder=3)
    vias(ax, ext); enquadrar(ax, ext)
    rotular(ax, rm[~rm.CD_MUN.isin(ABC)], size=4.6)
    for _, r in rm[rm.CD_MUN.isin(ABC)].iterrows():
        p = r.geometry.representative_point(); rotulo(ax, p.x, p.y, r.NM_MUN, size=4.4, cor="white", peso="bold", halo=False, zorder=12)
    coordenadas(ax, 20000)
    # quadro embutido: Estado de São Paulo
    ins = quadro_embutido(fig); est = mun.dissolve()
    ins.set_facecolor("#F7F6F3"); mun.plot(ax=ins, fc="#E6E3DE", ec="white", lw=0.15)
    rm.dissolve().plot(ax=ins, fc=CAPITAL, ec="#444444", lw=0.5); rm[rm.CD_MUN.isin(ABC)].dissolve().plot(ax=ins, fc=NAVY, ec="none")
    e_in = enquadrar(ins, tuple(est.total_bounds + np.array([-15000, -15000, 15000, 15000]))); ins.set_xticks([]); ins.set_yticks([])
    rotulo_quadro(ins, "Estado de São Paulo", embaixo=True)
    L = Legenda(leg); L.grupo("Região Metropolitana de São Paulo")
    L.item("ABC Paulista (sete municípios)", fc=NAVY); L.item("São Paulo (capital)", fc=CAPITAL)
    L.item("Demais municípios da RMSP", fc=MUN, ec="#bbbbbb", lw=0.4)
    L.espaco(); L.grupo("Infraestrutura de transporte"); legenda_base(L)
    norte_escala(esc, ax, 20)
    creditos(cred, "IBGE, malha municipal (2022); GeoSEADE, rodovias e ferrovias.")
    registra("mapa01", principal=ext, embutido=e_in)
    salvar(fig, "mapa01_localizacao_abc.png")


# ---------------------------------------------------------------------- utilitário: visão geral + ampliação
def par_de_quadros(titulo, ext_zoom, desenha, rot_zoom, passo_zoom=5000, largura_ov=None):
    fig, ov, zm, leg, esc, cred = moldura_zoom(titulo)
    cx, cy = (AREA_U.bounds[0] + AREA_U.bounds[2]) / 2, (AREA_U.bounds[1] + AREA_U.bounds[3]) / 2
    e_ov = janela(cx, cy, largura_ov or (AREA_U.bounds[2] - AREA_U.bounds[0]) + 6000, OV_POS)
    for a, e, det in ((ov, e_ov, False), (zm, ext_zoom, True)):
        base(a, e, area_estudo=True); desenha(a, e, det); enquadrar(a, e)
    coordenadas(ov, 20000); coordenadas(zm, passo_zoom)
    rotulo_quadro(ov, "Visão geral"); rotulo_quadro(zm, rot_zoom)
    ligar(fig, ov, zm, ext_zoom)
    return fig, ov, zm, leg, esc, cred, e_ov


# ---------------------------------------------------------------------- Mapa 2: expansão da Faixa Azul por fase
def m2():
    D = dados(); fa = D["fa"]
    sp = fa[fa.fase < 4]
    xs, ys = sp.geometry.x, sp.geometry.y
    cx, cy = np.percentile(xs, 50), np.percentile(ys, 50)
    larg = max(np.percentile(xs, 97) - np.percentile(xs, 3), (np.percentile(ys, 97) - np.percentile(ys, 3)) * 0.709) + 3000
    ez = janela(cx, cy, larg, ZM_POS)
    def desenha(a, e, det):
        vias(a, e, fino=not det); limites(a, municipais=True)
        for i, (nome, cor, _) in enumerate(FASES):
            f = fa[fa.fase == i]; a.scatter(f.geometry.x, f.geometry.y, s=1.4 if det else 0.5, color=cor, lw=0, zorder=9)
        if det: rotular(a, area, size=5.0, cor="#333333", ext=e)
    fig, ov, zm, leg, esc, cred, e_ov = par_de_quadros("Expansão da Faixa Azul por fase de implantação, capital e ABC Paulista, 2022 a 2025",
                                                       ez, desenha, "Ampliação: rede da capital")
    L = Legenda(leg); L.grupo("Logradouros com Faixa Azul,\npor fase de implantação")
    for nome, cor, _ in FASES: L.item(nome, "linha", fc=cor, lw=1.8)
    L.espaco(); L.grupo("Referências"); L.item("Limite do ABC Paulista", "linha", fc="#444444", lw=1.1)
    L.item("Limites municipais", "linha", fc="#8A847C", lw=0.6); legenda_base(L)
    leg.text(0.05, 0.05, "Traçado aproximado pelos sinistros\ngeorreferenciados em cada logradouro.", fontsize=5.0, color=CINZA, transform=leg.transAxes)
    norte_escala(esc, zm, 5)
    creditos(cred, "CET-SP, histórico de implantações; Infosiga SP (out. 2026); IBGE (2022); GeoSEADE.")
    registra("mapa02", visao_geral=e_ov, ampliacao=ez)
    salvar(fig, "mapa02_expansao_faixa_azul.png")
    # estatísticas: distribuição de cada fase pelos setores da capital
    st = {}
    for i, (nome, _, vias_) in enumerate(FASES[:4]):
        f = fa[fa.fase == i]; s = pd.Series([setor(x, y) for x, y in zip(f.geometry.x, f.geometry.y)]).value_counts(normalize=True)
        st[nome] = {k: round(100 * v, 1) for k, v in s.items()}
    ESTAT["mapa02_setores_por_fase"] = st


# ---------------------------------------------------------------------- Mapa 3: corredores do ABC
def m3():
    D = dados(); fa = D["fa"]; go = D["go"]
    abcfa = fa[fa.fase == 4]
    b = abcfa.total_bounds; cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    ez = janela(cx, cy, max(b[2] - b[0], (b[3] - b[1]) * 0.709) + 4500, ZM_POS)
    S = pd.read_csv(PROC + "geo/sinistros_rmsp.csv.gz", sep=";", dtype={"id_sinistro": str, "cod_ibge": str})
    S = S[(S.ano >= 2019) & (S.moto == True)]
    gs = gpd.GeoDataFrame(S, geometry=gpd.points_from_xy(S.lon, S.lat), crs=4326).to_crs(CRS)
    gs = gs[gs.within(box(*ez).buffer(2000))]
    ob = go[go.ano >= 2019]
    def desenha(a, e, det):
        if det: a.scatter(gs.geometry.x, gs.geometry.y, s=1.0, color="#8F857A", lw=0, alpha=0.75, zorder=4)
        vias(a, e, fino=not det); limites(a)
        a.scatter(fa.geometry.x, fa.geometry.y, s=1.6 if det else 0.5, color=NAVY, lw=0, zorder=9)
        if det:
            a.scatter(ob.geometry.x, ob.geometry.y, s=5.0, color=VERMELHO, ec="white", lw=0.3, zorder=10)
            rotular(a, rm, size=5.2, cor="#333333", ext=e)
            for via, f in abcfa.groupby("via"):
                xy = np.c_[f.geometry.x, f.geometry.y]; m = xy[np.argsort(xy[:, 0])][len(xy) // 2]
                rotulo(a, m[0], m[1] + 450, "Av. " + via.split(" (")[0], size=5.6, cor=NAVY, peso="bold", zorder=13, clip_on=True)
                PARAM.setdefault("rotulos_av", {})["Av. " + via.split(" (")[0]] = [float(m[0]), float(m[1] + 450)]
        else:
            abcfa_ = fa[fa.fase == 4]; a.scatter(abcfa_.geometry.x, abcfa_.geometry.y, s=2.0, color=ROXO, lw=0, zorder=10)
    fig, ov, zm, leg, esc, cred, e_ov = par_de_quadros("Corredores com Faixa Azul no ABC Paulista: sinistros e óbitos de motociclistas, 2019 a 2026",
                                                       ez, desenha, "Ampliação: Santo André e São Bernardo do Campo", passo_zoom=2000)
    L = Legenda(leg); L.grupo("Sinistralidade de motociclistas\n(2019 a 2026)")
    L.item("Sinistro com motocicleta envolvida", "ponto", fc="#8F857A", ms=2.0)
    L.item("Óbito de motociclista", "ponto", fc=VERMELHO, ms=3.0)
    L.espaco(); L.grupo("Faixa Azul"); L.item("Logradouros com Faixa Azul (traçado\npelos sinistros georreferenciados)", "linha", fc=NAVY, lw=1.6)
    L.item("Corredores do ABC (visão geral)", "linha", fc=ROXO, lw=1.6)
    L.espaco(); L.grupo("Referências"); L.item("Limite do ABC Paulista", "linha", fc="#444444", lw=1.1)
    L.item("Limites municipais", "linha", fc="#8A847C", lw=0.6); legenda_base(L)
    leg.text(0.05, 0.05, "2026: janeiro a setembro.", fontsize=5.0, color=CINZA, transform=leg.transAxes)
    norte_escala(esc, zm, 2)
    creditos(cred, "Infosiga SP, microdados de sinistros e pessoas (out. 2026); IBGE (2022); GeoSEADE.")
    registra("mapa03", visao_geral=e_ov, ampliacao=ez)
    salvar(fig, "mapa03_corredores_abc.png")
    st = {}
    for via, f in abcfa.groupby("via"):
        buf = gpd.GeoSeries(f.geometry.buffer(100), crs=CRS).union_all()
        st[via] = {"obitos_2019_2026_100m": int(ob[ob.within(buf)].obitos_moto.sum()),
                   "sinistros_moto_2019_2026_100m": int(gs.within(buf).sum())}
    ESTAT["mapa03_corredores"] = st


# ---------------------------------------------------------------------- Mapa 4: óbitos por hexágono
HEX = ["#FDCB97", "#FB9B4F", "#E8622A", "#A63C14"]; HROT = ["1", "2", "3 a 4", "5 ou mais"]
def m4():
    D = dados(); H, fa = D["H"], D["fa"]
    ez = janela(MZ[0], MZ[1] - 1500, 19000, ZM_POS)
    def desenha(a, e, det):
        H.plot(ax=a, color=[HEX[i] for i in H.classe], ec="white" if det else "none", lw=0.15, zorder=3)
        vias(a, e, fino=not det); limites(a)
        a.scatter(fa.geometry.x, fa.geometry.y, s=1.4 if det else 0.5, color=NAVY, lw=0, zorder=9)
        if det:
            a.add_patch(Rectangle((MZ[0] - 8000, MZ[1] - 8000), 16000, 16000, fill=False, ec="#222222", lw=0.8, ls=(0, (1, 1.5)), zorder=11))
            a.text(MZ[0] - 7800, MZ[1] + 7700, "setor central (16 km)", fontsize=4.8, va="top", color="#222222", zorder=12)
            a.plot(*MZ, marker="+", color="#222222", ms=5, mew=0.8, zorder=12)
        rotular(a, area, size=5.0 if det else 4.0, cor="#333333", ext=e)
    fig, ov, zm, leg, esc, cred, e_ov = par_de_quadros("Óbitos de motociclistas e vias com Faixa Azul, capital e ABC Paulista, 2022 a 2026",
                                                       ez, desenha, "Ampliação: centro expandido")
    L = Legenda(leg); L.grupo("Óbitos de motociclistas por\nhexágono de 1 km (2022 a 2026)")
    for c, lab in zip(HEX, HROT): L.item(lab, fc=c)
    L.espaco(); L.grupo("Faixa Azul"); L.item("Logradouros com Faixa Azul (traçado\npelos sinistros georreferenciados)", "linha", fc=NAVY, lw=1.6)
    L.espaco(); L.grupo("Referências"); L.item("Setor central (16 km a partir do marco zero)", "linha", fc="#222222", lw=0.8, ls=(0, (1, 1.5)))
    L.item("Limite do ABC Paulista", "linha", fc="#444444", lw=1.1); L.item("Limites municipais", "linha", fc="#8A847C", lw=0.6); legenda_base(L)
    tot = int(D["g"].obitos_moto.sum()); PARAM["tot_obitos"] = f"{tot:,}".replace(",", "."); PARAM["mz"] = [float(MZ[0]), float(MZ[1])]
    leg.text(0.05, 0.05, f"{tot:,} óbitos com coordenada no período.\n2026: janeiro a setembro.".replace(",", "."), fontsize=5.0, color=CINZA, transform=leg.transAxes)
    norte_escala(esc, zm, 5)
    creditos(cred, "Infosiga SP, microdados de sinistros e pessoas (out. 2026); CET-SP, histórico de implantações; IBGE (2022); GeoSEADE.")
    registra("mapa04", visao_geral=e_ov, ampliacao=ez)
    salvar(fig, "mapa04_obitos_hexagonos.png")


# ---------------------------------------------------------------------- Mapa 5: densidade de kernel e áreas críticas sem Faixa Azul
RAIO, CEL = 1000.0, 100.0
def kernel():
    from scipy.signal import fftconvolve
    g = dados()["g"]; x0, y0, x1, y1 = AREA_U.bounds
    x0, y0 = np.floor(x0 / CEL) * CEL - RAIO, np.floor(y0 / CEL) * CEL - RAIO
    nx, ny = int(np.ceil((x1 + RAIO - x0) / CEL)), int(np.ceil((y1 + RAIO - y0) / CEL))
    Hh, _, _ = np.histogram2d(g.geometry.y, g.geometry.x, bins=[ny, nx], range=[[y0, y0 + ny * CEL], [x0, x0 + nx * CEL]], weights=g.obitos_moto)
    k = int(RAIO / CEL); yy, xx = np.mgrid[-k:k + 1, -k:k + 1] * CEL; d2 = (xx ** 2 + yy ** 2) / RAIO ** 2
    K = np.where(d2 < 1, (1 - d2) ** 2, 0); K = K / (K.sum() * (CEL / 1000) ** 2)          # quártico; resultado em óbitos por km²
    Z = fftconvolve(Hh, K, mode="same"); Z[Z < 1e-6] = 0
    return Z[::-1], (x0, y0, x0 + nx * CEL, y0 + ny * CEL)


def m5():
    import matplotlib.colors as mcolors
    D = dados(); H, fa = D["H"], D["fa"]
    Z, (kx0, ky0, kx1, ky1) = kernel()
    try:
        import rasterio; from rasterio.transform import from_origin
        os.makedirs(QG + "camadas", exist_ok=True)
        with rasterio.open(QG + "camadas/kernel_obitos_moto_2022_2026.tif", "w", driver="GTiff", height=Z.shape[0], width=Z.shape[1], count=1,
                           dtype="float32", crs="EPSG:31983", transform=from_origin(kx0, ky1, CEL, CEL), nodata=0) as dst:
            dst.write(Z.astype("float32"), 1)
    except ImportError:
        pass
    crit = H[H.w >= 5]; sem = crit[~crit.com_fa]; com = crit[crit.com_fa]
    # ampliação: janela de 14 km que reúne mais hexágonos críticos sem Faixa Azul
    c = np.c_[sem.geometry.centroid.x, sem.geometry.centroid.y]
    melhor = max(((x, y) for x in np.arange(AREA_U.bounds[0], AREA_U.bounds[2], 1000) for y in np.arange(AREA_U.bounds[1], AREA_U.bounds[3], 1000)),
                 key=lambda p: ((abs(c[:, 0] - p[0]) < 7000) & (abs(c[:, 1] - p[1]) < 9800)).sum())
    ez = janela(melhor[0], melhor[1], 15000, ZM_POS)
    cores = mcolors.LinearSegmentedColormap.from_list("k", ["#FFF6C9", "#FDCB6E", "#F3913E", "#D9532B", "#9C2A12", "#5A1608"])
    vmax = float(np.percentile(Z[Z > 0], 99.5)); limiar = 0.15
    QUEBRAS = [limiar, 0.5, 1.5, 3.0, vmax]
    K4 = ["#FDE7A6", "#F7A54A", "#D9532B", "#7A1F0C"]; PARAM["quebras_kernel"] = [float(q) for q in QUEBRAS]
    def desenha(a, e, det):
        Zm = np.ma.masked_less(Z, limiar)
        a.imshow(Zm, extent=(kx0, kx1, ky0, ky1), cmap=mcolors.ListedColormap(K4), norm=mcolors.BoundaryNorm(QUEBRAS[:-1] + [1e9], 4),
                 alpha=0.9, zorder=3, interpolation="nearest")
        vias(a, e, fino=not det); limites(a)
        a.scatter(fa.geometry.x, fa.geometry.y, s=1.4 if det else 0.5, color=NAVY, lw=0, zorder=9)
        com.boundary.plot(ax=a, color="#2F6DB5", lw=0.9 if det else 0.4, zorder=10)
        sem.boundary.plot(ax=a, color="#111111", lw=1.1 if det else 0.5, zorder=10)
        rotular(a, area, size=5.0 if det else 4.0, cor="#333333", ext=e)
    fig, ov, zm, leg, esc, cred, e_ov = par_de_quadros("Densidade de óbitos de motociclistas e áreas críticas sem Faixa Azul, capital e ABC Paulista, 2022 a 2026",
                                                       ez, desenha, "Ampliação: maior concentração de áreas críticas sem Faixa Azul")
    L = Legenda(leg); L.grupo("Densidade de óbitos de motociclistas por km²\n(kernel quártico, raio de 1 km)")
    for (lo, hi), lab in zip(zip(QUEBRAS[:-1], QUEBRAS[1:]), ["0,15 a 0,5", "0,5 a 1,5", "1,5 a 3", "mais de 3"]):
        L.item(lab, fc=K4[["0,15 a 0,5", "0,5 a 1,5", "1,5 a 3", "mais de 3"].index(lab)])
    L.espaco(); L.grupo("Hexágonos de 1 km com cinco ou mais óbitos")
    L.item("Com Faixa Azul a até 100 m", fc="none", ec="#2F6DB5", lw=0.9); L.item("Sem Faixa Azul a até 100 m", fc="none", ec="#111111", lw=1.1)
    L.espaco(); L.grupo("Referências"); L.item("Logradouros com Faixa Azul", "linha", fc=NAVY, lw=1.6)
    L.item("Limite do ABC Paulista", "linha", fc="#444444", lw=1.1); legenda_base(L, ferro=False)
    leg.text(0.05, 0.05, "Densidade acumulada no período, em células\nde 100 m. 2026: janeiro a setembro.", fontsize=5.0, color=CINZA, transform=leg.transAxes)
    norte_escala(esc, zm, 5)
    creditos(cred, "Infosiga SP, microdados de sinistros e pessoas (out. 2026); CET-SP, histórico de implantações; IBGE (2022); GeoSEADE.")
    registra("mapa05", visao_geral=e_ov, ampliacao=ez)
    salvar(fig, "mapa05_kernel_areas_criticas.png")
    st = pd.Series([setor(p.x, p.y) if AREA_U.contains(p) and rm[rm.CD_MUN == SPC].union_all().contains(p) else "ABC"
                    for p in sem.geometry.centroid]).value_counts()
    ESTAT["mapa05_quebras"] = [round(q, 2) for q in QUEBRAS]
    ESTAT["mapa05"] = {"criticos": int(len(crit)), "criticos_sem_fa": int(len(sem)), "sem_fa_por_setor": {k: int(v) for k, v in st.items()},
                       "sem_fa_na_ampliacao": int(sum(1 for p in sem.geometry.centroid if box(*ez).contains(p))),
                       "obitos_em_criticos_sem_fa": int(sem.w.sum()), "densidade_max_p995": round(vmax, 2),
                       "ampliacao_setor": setor(*melhor), "ampliacao_municipio": rm[rm.contains(Point(melhor))].NM_MUN.tolist()}


# ---------------------------------------------------------------------- Mapa 6: favelas
def m6():
    D = dados(); g, fa = D["g"], D["fa"]
    F = gpd.read_file(GEO + "fcu_rmsp.gpkg").to_crs(CRS); F = F[F.intersects(box(*AREA_U.bounds).buffer(5000))]
    b250 = F.geometry.buffer(250).union_all()
    perto = g[g.within(b250)]
    c = np.c_[perto.geometry.x, perto.geometry.y]; w = perto.obitos_moto.values
    melhor = max(((x, y) for x in np.arange(AREA_U.bounds[0], AREA_U.bounds[2], 1000) for y in np.arange(AREA_U.bounds[1], AREA_U.bounds[3], 1000)),
                 key=lambda p: w[(abs(c[:, 0] - p[0]) < 6000) & (abs(c[:, 1] - p[1]) < 8400)].sum())
    ez = janela(melhor[0], melhor[1], 12500, ZM_POS)
    def desenha(a, e, det):
        F[F.intersects(box(*e))].plot(ax=a, fc=ROXO, ec=ROXO, lw=0.15, alpha=0.75, zorder=3)
        vias(a, e, fino=not det)
        a.scatter(g.geometry.x, g.geometry.y, s=4.0 if det else 0.6, color="#E8622A", ec="white" if det else "none", lw=0.2, alpha=0.9, zorder=8)
        a.scatter(fa.geometry.x, fa.geometry.y, s=1.4 if det else 0.5, color=NAVY, lw=0, zorder=9)
        limites(a); rotular(a, area, size=5.0 if det else 4.0, cor="#333333", ext=e)
    fig, ov, zm, leg, esc, cred, e_ov = par_de_quadros("Favelas e comunidades urbanas, óbitos de motociclistas e Faixa Azul, capital e ABC Paulista",
                                                       ez, desenha, "Ampliação: maior concentração de óbitos junto a favelas", passo_zoom=2000)
    L = Legenda(leg); L.grupo("Territórios"); L.item("Favelas e comunidades urbanas (2022)", fc=ROXO, ec=ROXO, lw=0.3)
    L.espaco(); L.grupo("Sinistralidade e intervenção")
    L.item("Óbito de motociclista (2022 a 2026)", "ponto", fc="#E8622A", ms=2.6)
    L.item("Logradouros com Faixa Azul (traçado\npelos sinistros georreferenciados)", "linha", fc=NAVY, lw=1.6)
    L.espaco(); L.grupo("Referências"); L.item("Limite do ABC Paulista", "linha", fc="#444444", lw=1.1)
    L.item("Limites municipais", "linha", fc="#8A847C", lw=0.6); legenda_base(L)
    leg.text(0.05, 0.05, "2026: janeiro a setembro.", fontsize=5.0, color=CINZA, transform=leg.transAxes)
    norte_escala(esc, zm, 2)
    creditos(cred, "IBGE, Censo Demográfico 2022, favelas e comunidades urbanas (2024); Infosiga SP (out. 2026); CET-SP; IBGE (2022); GeoSEADE.")
    registra("mapa06", visao_geral=e_ov, ampliacao=ez)
    salvar(fig, "mapa06_favelas.png")
    dentro = g[g.within(box(*ez))]; dentro_f = dentro[dentro.within(b250)]
    ESTAT["mapa06"] = {"ampliacao_obitos": int(dentro.obitos_moto.sum()), "ampliacao_obitos_250m_favela": int(dentro_f.obitos_moto.sum()),
                       "ampliacao_obitos_100m_fa": int(dentro[dentro.within(D["b100"])].obitos_moto.sum()),
                       "ampliacao_setor": setor(*melhor), "ampliacao_municipio": rm[rm.contains(Point(melhor))].NM_MUN.tolist()}


# ---------------------------------------------------------------------- mapas metropolitanos com ampliação do ABC
def br_(v, nd=1): return f"{v:.{nd}f}".replace(".", ",")

def coropletico(t, col, titulo, nome, classes, rotulos_cl, grupo, fontes, fmt, cores=LARANJAS, media=None, chave=None):
    fig, ax, leg, esc, cred = moldura(titulo)
    ext = base(ax, EXT_RM)
    cl = np.digitize(t[col], classes[1:-1]); t = t.assign(cor=[cores[i] for i in cl])
    t.plot(ax=ax, color=t.cor, ec="white", lw=0.8, zorder=3)
    abc_lim.boundary.plot(ax=ax, color=NAVY, lw=1.6, zorder=8)
    vias(ax, ext); enquadrar(ax, ext)
    for _, r in t.iterrows():
        if r.CD_MUN in ABC: continue
        p = r.geometry.representative_point(); rotulo(ax, p.x, p.y, fmt(r[col]), size=4.6, cor="#222222", zorder=12)
    coordenadas(ax, 20000)
    ins = quadro_embutido(fig)
    b = abc_lim.total_bounds; ar_in = (IN_POS[2] * W_CM) / (IN_POS[3] * H_CM)
    e_in = janela((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, max(b[2] - b[0], (b[3] - b[1]) * ar_in) * 1.05, IN_POS)
    viz[viz.intersects(box(*e_in))].plot(ax=ins, fc="#E9E7E3", ec="white", lw=0.5)
    t.plot(ax=ins, color=t.cor, ec="white", lw=0.8, zorder=3); abc_lim.boundary.plot(ax=ins, color=NAVY, lw=1.6, zorder=8)
    vias(ins, e_in); enquadrar(ins, e_in); ins.set_xticks([]); ins.set_yticks([])
    for _, r in t[t.CD_MUN.isin(ABC)].iterrows():
        p = r.geometry.representative_point()
        rotulo(ins, p.x, p.y, f"{r.NM_MUN}\n{fmt(r[col])}", size=4.0, cor="#222222", zorder=12, clip_on=True, linespacing=1.0)
    rotulo_quadro(ins, "Ampliação: ABC Paulista", embaixo=True); ligar(fig, ax, ins, e_in, cantos="abaixo")
    L = Legenda(leg); L.grupo(grupo)
    for c, lab in zip(cores, rotulos_cl): L.item(lab, fc=c, ec="#bbbbbb", lw=0.3)
    if media:
        L.espaco(0.005); leg.text(0.05, L.y, media, fontsize=5.4, color=CINZA, transform=leg.transAxes, va="center"); L.espaco(0.04)
    L.espaco(); L.grupo("Referências"); L.item("Limite do ABC Paulista", "linha", fc=NAVY, lw=1.4); legenda_base(L)
    leg.text(0.05, 0.06, "Valores rotulados no centro de cada município.", fontsize=5.0, color=CINZA, transform=leg.transAxes)
    norte_escala(esc, ax, 20); creditos(cred, fontes)
    registra(chave or nome[:-4], principal=ext, embutido=e_in)
    salvar(fig, nome)


def m7_m8_extras():
    t = tab_municipal()
    PARAM["taxa_rmsp"] = br_(10000 * t.obitos_22_25.sum() / 4 / t.moto.sum())
    coropletico(t, "taxa_frota", "Óbitos de motociclistas por frota de motocicletas, municípios da RMSP, 2022 a 2025",
                "mapa08_taxa_obitos_frota.png", [0, 1.5, 2.5, 3.5, 4.5, 1e9],
                ["até 1,5", "1,5 a 2,5", "2,5 a 3,5", "3,5 a 4,5", "mais de 4,5"], "Óbitos de motociclistas por ano,\npor 10 mil motocicletas",
                "Infosiga SP, microdados (out. 2026); DETRAN-SP, frota ativa (out. 2026); IBGE (2022); GeoSEADE.", lambda v: br_(v),
                media=f"RMSP: {br_(10000 * t.obitos_22_25.sum() / 4 / t.moto.sum())}", chave="mapa08")
    coropletico(t, "pct_ear", "Atividade remunerada entre os habilitados para motocicleta, municípios da RMSP, outubro de 2026",
                "mapa07_ear_habilitados.png", [0, 34, 38, 42, 46, 100],
                ["até 34%", "34 a 38%", "38 a 42%", "42 a 46%", "mais de 46%"], "Habilitados na categoria A com\natividade remunerada declarada",
                "DETRAN-SP, condutores habilitados ativos (out. 2026); IBGE (2022); GeoSEADE.", lambda v: br_(v), media="Média estadual: 34,3%", chave="mapa07")
    coropletico(t, "frota_pct", "Participação de motocicletas na frota ativa, municípios da RMSP, outubro de 2026",
                "extra_frota_motos_rmsp.png", [0, 12, 15, 18, 21, 100], ["até 12%", "12 a 15%", "15 a 18%", "18 a 21%", "mais de 21%"],
                "Motocicletas na frota ativa", "DETRAN-SP, frota ativa (out. 2026); IBGE (2022); GeoSEADE.", lambda v: br_(v), media="Média estadual: 21,6%", chave="extra_frota")
    coropletico(t, "renda22", "Rendimento médio mensal do responsável pelo domicílio, municípios da RMSP, Censo 2022",
                "extra_renda_rmsp.png", [0, 2500, 3000, 3500, 4500, 1e9],
                ["até R$ 2.500", "R$ 2.500 a 3.000", "R$ 3.000 a 3.500", "R$ 3.500 a 4.500", "mais de R$ 4.500"], "Rendimento médio do responsável",
                "IBGE, Censo Demográfico 2022, agregados por municípios, rendimento do responsável (2026); GeoSEADE.",
                lambda v: br_(v / 1000) + " mil", cores=["#E8F0F7", "#BCD2E6", "#86AECF", "#4F80AE", "#1F4E79"], chave="extra_renda")
    from scipy import stats
    cap = t[t.CD_MUN == SPC].iloc[0]; a = t[t.CD_MUN.isin(ABC)]
    ESTAT["mapa08"] = {"rmsp": round(10000 * t.obitos_22_25.sum() / 4 / t.moto.sum(), 2), "capital": round(cap.taxa_frota, 2),
                       "abc": round(10000 * a.obitos_22_25.sum() / 4 / a.moto.sum(), 2),
                       "demais": round(10000 * t[~t.CD_MUN.isin(list(ABC) + [SPC])].obitos_22_25.sum() / 4 / t[~t.CD_MUN.isin(list(ABC) + [SPC])].moto.sum(), 2),
                       "abc_municipios": {r.NM_MUN: round(r.taxa_frota, 2) for r in a.itertuples()},
                       "maiores": {r.NM_MUN: round(r.taxa_frota, 2) for r in t.nlargest(5, "taxa_frota").itertuples()},
                       "menores": {r.NM_MUN: round(r.taxa_frota, 2) for r in t.nsmallest(5, "taxa_frota").itertuples()},
                       "spearman_taxa_ear": [round(v, 3) for v in stats.spearmanr(t.taxa_frota, t.pct_ear)],
                       "spearman_taxa_renda": [round(v, 3) for v in stats.spearmanr(t.taxa_frota, t.renda22)],
                       "spearman_taxa_frota_pct": [round(v, 3) for v in stats.spearmanr(t.taxa_frota, t.frota_pct)],
                       "obitos_22_25_rmsp": int(t.obitos_22_25.sum())}
    t.drop(columns=["geometry", "cor"], errors="ignore").to_csv(OUT + "tabela_municipios_rmsp.csv", sep=";", decimal=",", index=False)


TODOS = {"m1": m1, "m2": m2, "m3": m3, "m4": m4, "m5": m5, "m6": m6, "m78": m7_m8_extras}
if __name__ == "__main__":
    pedidos = [a for a in sys.argv[1:] if a in TODOS] or list(TODOS)
    for k in pedidos: TODOS[k](); print("ok", k)
    fe, fs = QG + "extensoes_mapas.json", os.path.join(RAIZ, "outputs", "validacao", "estatisticas_mapas.json")
    ant_e = json.load(open(fe)) if os.path.exists(fe) else {}; ant_s = json.load(open(fs)) if os.path.exists(fs) else {}
    ant_e = {k: v for k, v in ant_e.items() if isinstance(v, dict)}
    ant_e.update(EXTENSOES); ant_s.update(ESTAT)
    json.dump(ant_e, open(fe, "w"), indent=1, ensure_ascii=False); json.dump(ant_s, open(fs, "w"), indent=1, ensure_ascii=False)
    fp = QG + "parametros_mapas.json"; ant_p = json.load(open(fp)) if os.path.exists(fp) else {}; ant_p.update(PARAM)
    json.dump(ant_p, open(fp, "w"), indent=1, ensure_ascii=False)
