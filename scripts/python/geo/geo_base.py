"""geo_base.py: bases e procedimentos espaciais da dissertação (sem desenho de mapas).

Reúne a leitura das malhas, a seleção da área de estudo (capital e ABC Paulista), a reconstituição do traçado
da Faixa Azul pelos sinistros georreferenciados, a grade hexagonal de 1 km, a densidade de kernel e a tabela
municipal da RMSP. É importado por estatisticas_espaciais.py e camadas.py.
"""
import os, sys, unicodedata, warnings
warnings.filterwarnings("ignore")
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
RAIZ = os.path.abspath(os.path.join(AQUI, "..", "..", ".."))
import numpy as np, pandas as pd, geopandas as gpd
from shapely.geometry import Polygon, box, Point

CRS = 31983                                  # SIRGAS 2000 / UTM 23S
GEO = os.path.join(RAIZ, "data", "raw", "geo") + os.sep
PROC = os.path.join(RAIZ, "data", "processed") + os.sep
VALID = os.path.join(RAIZ, "outputs", "validacao") + os.sep
os.makedirs(VALID, exist_ok=True)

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
CAPITAL_U = rm[rm.CD_MUN == SPC].union_all()
abc_lim = rm[rm.CD_MUN.isin(ABC)].dissolve()
EXT_RM = tuple(rm.total_bounds + np.array([-6000, -4000, 6000, 4000]))
_mz = gpd.GeoSeries([Point(*MARCO_ZERO)], crs=4326).to_crs(CRS).iloc[0]; MZ = (_mz.x, _mz.y)

# Janelas de recorte das análises locais (Mapas 5 e 6): retângulos com razão largura/altura fixa,
# centrados no ponto que maximiza o critério de cada análise.
RAZAO_JANELA = (0.412 * 24) / (0.912 * 15.3)
def janela(cx, cy, largura, razao=RAZAO_JANELA):
    return (cx - largura / 2, cy - largura / razao / 2, cx + largura / 2, cy + largura / razao / 2)


def hexgrid(xy, w, size):
    """Agrega pesos w em hexágonos de lado size (577,35 m: hexágonos de cerca de 1 km entre faces opostas)."""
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
    """Traçado aproximado da Faixa Azul: sinistros (2019 em diante) nos logradouros com o dispositivo,
    mantidos os pontos com ao menos quatro vizinhos a 300 m no mesmo logradouro."""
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


# Fases de implantação (CET-SP, histórico de implantações) e logradouros de cada fase
FASES = [("Piloto e 1ª expansão (2022)", ["23 de Maio", "Bandeirantes", "Afonso D'Escragnolle Taunay"]),
         ("2ª expansão (set. a dez. 2023)", ["Prestes Maia (Norte-Sul)", "Tiradentes", "Santos Dumont", "Rubem Berta", "Moreira Guimarães",
                                             "Sumaré", "Paulo VI", "Nações Unidas", "Miguel Yunes", "Faria Lima", "Zaki Narchi",
                                             "Luiz Dumont Villares", "Jacu Pêssego", "Avenida do Estado"]),
         ("3ª expansão (mar. a jul. 2024)", ["Washington Luís", "Gastão Vidigal", "Braz Leme", "Eliseu de Almeida", "Tancredo Neves",
                                              "Complexo Maria Maluf", "Anhaia Mello", "Elevado João Goulart", "Cursino", "Aricanduva",
                                              "Salim Farah Maluf", "Carvalho Pinto", "Calim Eid", "Dom Hélder Câmara", "Inajar de Souza"]),
         ("4ª expansão (set. e out. 2024)", ["Teotônio Vilela", "Escola Politécnica", "Abraão de Morais", "Ricardo Jafet"]),
         ("ABC Paulista (Santo André e São Bernardo)", ["Prestes Maia (Santo André)", "Lions (São Bernardo do Campo)"])]
FASE_DE = {v: i for i, (_, vs) in enumerate(FASES) for v in vs}


def setor(x, y):
    """Setor da capital em relação ao marco zero: centro (quadrado de 16 km) ou quadrante norte, sul, leste, oeste."""
    dx, dy = x - MZ[0], y - MZ[1]
    if abs(dx) <= 8000 and abs(dy) <= 8000: return "centro"
    a = np.degrees(np.arctan2(dy, dx)) % 360
    return "norte" if 45 <= a < 135 else "oeste" if 135 <= a < 225 else "sul" if 225 <= a < 315 else "leste"


_cache = {}
def dados():
    """Óbitos de motociclistas na área de estudo, hexágonos 2022 a 2026 e pontos da Faixa Azul (com faixa de 100 m)."""
    if _cache: return _cache
    O = pd.read_csv(PROC + "geo/obitos_moto_rmsp.csv.gz", sep=";", dtype={"id_sinistro": str, "cod_ibge": str})
    go = gpd.GeoDataFrame(O, geometry=gpd.points_from_xy(O.lon, O.lat), crs=4326).to_crs(CRS)
    go = go[go.within(AREA_U)]
    g = go[(go.ano >= 2022) & (go.ano <= 2026)]
    H = hexgrid(np.c_[g.geometry.x, g.geometry.y], g.obitos_moto.values, 577.35)
    fa = pontos_fa(); fa["fase"] = fa.via.map(FASE_DE)
    b100 = gpd.GeoSeries(fa.geometry.buffer(100), crs=CRS).union_all()
    H["com_fa"] = H.intersects(b100)
    _cache.update(go=go, g=g, H=H, fa=fa, b100=b100)
    return _cache


def tab_municipal():
    """Frota, habilitados, renda e óbitos de motociclistas (2022 a 2025) nos 39 municípios da RMSP."""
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


RAIO, CEL = 1000.0, 100.0
def kernel():
    """Densidade de kernel quártico (raio de 1 km, células de 100 m) dos óbitos 2022 a 2026, em óbitos por km²."""
    from scipy.signal import fftconvolve
    g = dados()["g"]; x0, y0, x1, y1 = AREA_U.bounds
    x0, y0 = np.floor(x0 / CEL) * CEL - RAIO, np.floor(y0 / CEL) * CEL - RAIO
    nx, ny = int(np.ceil((x1 + RAIO - x0) / CEL)), int(np.ceil((y1 + RAIO - y0) / CEL))
    Hh, _, _ = np.histogram2d(g.geometry.y, g.geometry.x, bins=[ny, nx], range=[[y0, y0 + ny * CEL], [x0, x0 + nx * CEL]], weights=g.obitos_moto)
    k = int(RAIO / CEL); yy, xx = np.mgrid[-k:k + 1, -k:k + 1] * CEL; d2 = (xx ** 2 + yy ** 2) / RAIO ** 2
    K = np.where(d2 < 1, (1 - d2) ** 2, 0); K = K / (K.sum() * (CEL / 1000) ** 2)
    Z = fftconvolve(Hh, K, mode="same"); Z[Z < 1e-6] = 0
    return Z[::-1], (x0, y0, x0 + nx * CEL, y0 + ny * CEL)


def busca_janela(pts_xy, peso, meia_l, meia_a):
    """Centro (grade de 1 km sobre a área de estudo) do retângulo 2*meia_l x 2*meia_a com maior soma de pesos."""
    b = AREA_U.bounds
    return max(((x, y) for x in np.arange(b[0], b[2], 1000) for y in np.arange(b[1], b[3], 1000)),
               key=lambda p: peso[(abs(pts_xy[:, 0] - p[0]) < meia_l) & (abs(pts_xy[:, 1] - p[1]) < meia_a)].sum())
