"""10_figuras.py: gera as Figuras 1 a 15 da dissertação a partir de data/processed (padrão visual único)."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.patches import Wedge, Circle
import os
import numpy as np, pandas as pd, datetime as dt
from config import RAW, PROC, FIG
from scipy import stats

from config import NAVY, ROXO, CLARO, CINZA, GRADE
plt.rcParams.update({
    "font.family": "Liberation Sans", "font.size": 10.5,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": "#333333", "axes.labelcolor": "#222222",
    "xtick.color": "#333333", "ytick.color": "#333333",
    "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRADE, "grid.linewidth": 0.8,
    "axes.axisbelow": True, "legend.frameon": False, "legend.fontsize": 9.5,
    "savefig.dpi": 300, "figure.dpi": 100, "svg.fonttype": "none", "pdf.fonttype": 42,
})
W, H = 8.4, 4.3
OUT = FIG + os.sep
br = lambda v, d=1: f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")
milhar = matplotlib.ticker.FuncFormatter(lambda v, p: br(v, 0))

def nota(ax, txt):
    ax.text(1, -0.13, txt, transform=ax.transAxes, ha="right", va="top", fontsize=8.5, color=CINZA)

def salva(fig, nome):
    fig.savefig(OUT + nome, bbox_inches="tight", pad_inches=0.08, facecolor="white")
    for ext in ("svg", "pdf"):  # versões vetoriais editáveis (textos como texto)
        fig.savefig(OUT + "vetor/" + nome.replace(".png", "." + ext), bbox_inches="tight", pad_inches=0.08, facecolor="white")
    plt.close(fig)

ser = pd.read_csv(os.path.join(PROC, "infosiga_series_anuais.csv"), sep=";")
ser = ser[ser.ano >= 2015].reset_index(drop=True)
abc = pd.read_csv(os.path.join(PROC, "abc_base_analitica.csv"), sep=";")
det_sp = pd.read_csv(os.path.join(PROC, "detran_municipios_sp.csv"), sep=";")
MEDIA_EST = 100 * det_sp.moto.sum() / det_sp.total.sum()
sim = pd.read_csv(os.path.join(PROC, "sim_series_anuais.csv"), sep=";").set_index("ano")
simabc = pd.read_csv(os.path.join(PROC, "sim_abc_municipios.csv"), sep=";")
bm = pd.read_csv(os.path.join(PROC, "sim_brasil_motociclistas_anual.csv"), sep=";").set_index("ano").obitos_V20_V39
cap_tot = list(ser.capital_obitos)
anos = list(ser.ano)
S = ser.set_index("ano")
# ------------------------------------------------------------- Figura 1
itens = [("Brasil, óbitos de motociclistas\n(SIM, 2015-2025)", 100 * (bm[2025] / bm[2015] - 1), NAVY),
         ("Estado de SP, óbitos no trânsito\n(2015-2025)", 100 * (S.estado_obitos[2025] / S.estado_obitos[2015] - 1), CINZA),
         ("Estado de SP, óbitos de motociclistas\n(2015-2025)", 100 * (S.estado_moto[2025] / S.estado_moto[2015] - 1), NAVY),
         ("Capital, óbitos no trânsito\n(2015-2025)", 100 * (S.capital_obitos[2025] / S.capital_obitos[2015] - 1), CINZA),
         ("Capital, óbitos de motociclistas\n(2015-2025)", 100 * (S.capital_moto[2025] / S.capital_moto[2015] - 1), NAVY)]
fig, ax = plt.subplots(figsize=(W, H))
y = np.arange(len(itens))[::-1]
for yi, (lab, v, c) in zip(y, itens):
    ax.barh(yi, v, color=c, height=0.58)
    ax.text(v + (0.8 if v > 0 else -0.8), yi, ("+" if v > 0 else "") + br(v), va="center",
            ha="left" if v > 0 else "right", fontsize=9.5, color=c)
ax.set_yticks(y, [i[0] for i in itens], fontsize=9.5)
ax.axvline(0, color="#333333", lw=0.9)
ax.grid(axis="x"); ax.grid(axis="y", visible=False)
ax.set_xlim(-12, 48); ax.set_xlabel("variação percentual no período (%)")
ax.tick_params(axis="y", length=0)
salva(fig, "figura01_variacao_obitos.png")

# ------------------------------------------------------------- Figura 2 (esquema)
fig, ax = plt.subplots(figsize=(W, 5.4)); ax.set_aspect("equal"); ax.axis("off"); ax.grid(False)
R = 4.0
ax.add_patch(Circle((0, 0), R, fc="#F4F6F9", ec="#B8C4D2", lw=1))
ax.add_patch(Circle((0, 0), 2.5, fc="none", ec="#C9D3DE", lw=0.8, ls=(0, (3, 3))))
ax.add_patch(Wedge((0, 0), R, 195, 255, fc=CLARO, ec="none", alpha=0.85))
ax.add_patch(Circle((0, 0), 1.1, fc="#D9E2EC", ec="none"))
ax.text(0, 0, "centro\nprincipal", ha="center", va="center", fontsize=9, color="#222222")
def P(ang, r):
    a = np.deg2rad(ang); return r * np.cos(a), r * np.sin(a)
for ang in (203, 222, 243):
    x0, y0 = P(ang, 1.1); x1, y1 = P(ang, R - 0.15)
    ax.plot([x0, x1], [y0, y1], color=NAVY, lw=2.6, solid_capstyle="round")
ax.text(-6.1, -4.9, "setor de concentração\ndas camadas de alta renda,\ncom a expansão recente\nda rede sobre trilhos", ha="left", va="center", fontsize=8.8, color=NAVY)
# ferrovia histórica rumo ao sudeste
fer = [P(-30, r) for r in (1.1, 4.5, 5.5, 6.5, 7.4, 8.2)]
fer[4] = (fer[4][0] + 0.1, fer[4][1] - 0.35); fer[5] = (fer[5][0] + 0.1, fer[5][1] - 0.8)
ax.plot([p[0] for p in fer], [p[1] for p in fer], color=ROXO, lw=1.8)
for n, p in zip(["São Caetano do Sul", "Santo André", "Mauá", "Ribeirão Pires", "Rio Grande da Serra"], fer[1:]):
    ax.plot(*p, "o", ms=7.5, color=ROXO, mec="white", mew=1, zorder=5)
    ax.text(p[0] + 0.25, p[1] + 0.2, n, fontsize=8.6, zorder=6)
# corredor ABD: Santo André, São Bernardo, Diadema, de volta à capital
abd = [fer[2], P(-55, 5.6), P(-80, 5.0), P(-100, 3.9)]
ax.plot([p[0] for p in abd], [p[1] for p in abd], color=ROXO, lw=1.6, ls=(0, (4, 2)))
for n, p in zip(["São Bernardo do Campo", "Diadema"], abd[1:3]):
    ax.plot(*p, "o", ms=7.5, color=ROXO, mec="white", mew=1, zorder=5)
    ax.text(p[0] + 0.25, p[1] - 0.45, n, fontsize=8.6, zorder=6)
ax.plot([], [], color=ROXO, lw=1.8, label="ferrovia histórica (Linha 10-Turquesa)")
ax.plot([], [], color=ROXO, lw=1.6, ls=(0, (4, 2)), label="corredor metropolitano de ônibus (Corredor ABD)")
ax.plot([], [], color=NAVY, lw=2.6, label="eixos de expansão recente da rede sobre trilhos")
ax.legend(loc="upper right", fontsize=8.8, bbox_to_anchor=(1.0, 1.0))
ax.text(-5.2, 3.3, "Município de\nSão Paulo", fontsize=9, color=CINZA)
ax.annotate("", xy=(-5.6, 4.6), xytext=(-5.6, 3.7), arrowprops=dict(arrowstyle="-|>", color=CINZA, lw=0.9))
ax.text(-5.45, 4.25, "N", fontsize=9, color=CINZA)
ax.text(8.9, -6.4, "esquema interpretativo, sem escala", fontsize=8.3, color=CINZA, ha="right")
ax.set_xlim(-6.2, 9.4); ax.set_ylim(-6.6, 4.8)
salva(fig, "figura02_estrutura_setorial.png")

# ------------------------------------------------------------- Figura 3 (expansão)
ev0 = pd.read_csv(os.path.join(RAW, "cet", "cet_historico_implantacoes_km.csv"), sep=";")
ev = list(zip(ev0.data, ev0.km))
d = [pd.Timestamp(a) for a, _ in ev]; km = np.cumsum([k for _, k in ev])
d2 = d + [pd.Timestamp("2026-10-31")]; km2 = list(km) + [km[-1]]
fig, ax = plt.subplots(figsize=(W, H))
ax.step(d2, km2, where="post", color=NAVY, lw=2.2)
ax.plot(d, km, "o", color=NAVY, ms=4.5)
marcos = [("2025-03-13", "Portaria\n217/2025"), ("2026-04-15", "2º Relatório\nConsolidado"),
          ("2026-09-21", "SENATRAN: sem\nato decisório")]
for i, (dd, lab) in enumerate(marcos):
    x = pd.Timestamp(dd); ax.axvline(x, color=ROXO, ls=(0, (4, 3)), lw=1.1)
    ax.text(x - pd.Timedelta(days=12), (125, 90, 55)[i], lab, color=ROXO, fontsize=8.8, va="top", ha="right",
            bbox=dict(fc="white", ec="none", pad=1.5))
ax.text(pd.Timestamp("2022-02-20"), 18, "piloto na\nAv. 23 de Maio", fontsize=8.8, color=CINZA)
ax.set_ylabel("extensão acumulada (km)"); ax.set_ylim(0, 260)
ax.xaxis.set_major_locator(mdates.YearLocator()); ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
ax.set_xlim(pd.Timestamp("2021-12-01"), pd.Timestamp("2026-12-31"))
ax.text(pd.Timestamp("2025-08-10"), km[-1] + 7, br(km[-1]) + " km", color=NAVY, fontsize=9.5, weight="bold")
salva(fig, "figura03_expansao_faixa_azul.png")

# ------------------------------------------------------------- Figura 4 (corredores)
cor = pd.read_csv(os.path.join(PROC, "infosiga_corredores_abc.csv"), sep=";")
pm = cor[cor.corredor.str.contains("Prestes")].set_index("ano").sinistros_com_moto.to_dict()
li = cor[cor.corredor.str.contains("Lions")].set_index("ano").sinistros_com_moto.to_dict()
fig, ax = plt.subplots(figsize=(W, H))
ax.plot(list(li), list(li.values()), "-o", color=NAVY, lw=2, ms=5, label="Av. Lions (São Bernardo do Campo)")
ax.plot(list(pm), list(pm.values()), "-o", color=ROXO, lw=2, ms=5, label="Av. Prestes Maia (Santo André)")
ax.axvspan(2025.5, 2026.4, color="#F1F1F1", zorder=0)
ax.set_xticks(list(pm)); ax.set_xlim(2018.7, 2026.4); ax.set_ylim(0, 55)
ax.set_ylabel("sinistros com envolvimento\nde motocicleta")
ax.legend(loc="upper left", ncol=2, bbox_to_anchor=(0, 1.1))
nota(ax, "2026: janeiro a setembro")
salva(fig, "figura04_corredores_abc.png")

# ------------------------------------------------------------- Figura 5 (duas bases)
sim_tot = list(sim.capital_total_oco.loc[2015:2025])
inf_tot = cap_tot[:11]
sim_mot = sim.capital_moto_oco.loc[2015:2025].astype(int).to_dict()
inf_mot = dict(zip(anos, ser.capital_moto))
fig, (a1, a2) = plt.subplots(1, 2, figsize=(W, H))
a1.plot(anos[:11], inf_tot, "-o", color=NAVY, lw=2, ms=4.5, label="Infosiga SP")
a1.plot(anos[:11], sim_tot, "-o", color=ROXO, lw=2, ms=4.5, label="SIM, por local de ocorrência")
a1.set_title("(a) todos os modos, 2015 a 2025", fontsize=10, loc="left")
a1.set_xticks(range(2015, 2026, 2)); a1.set_ylim(0, 1250); a1.yaxis.set_major_formatter(milhar)
a1.set_ylabel("óbitos no município de São Paulo")
a2.plot(list(sim_mot), [inf_mot[k] for k in sim_mot], "-o", color=NAVY, lw=2, ms=4.5)
a2.plot(list(sim_mot), list(sim_mot.values()), "-o", color=ROXO, lw=2, ms=4.5)
a2.set_title("(b) motociclistas, 2015 a 2025", fontsize=10, loc="left")
a2.set_xticks(range(2015, 2026, 2)); a2.set_ylim(0, 550)
a1.legend(loc="upper left", ncol=2, bbox_to_anchor=(0, 1.2))
fig.tight_layout(w_pad=2.5)
salva(fig, "figura05_duas_bases.png")

# ------------------------------------------------------------- Figura 6 (participação)
pe = 100 * ser.estado_moto / ser.estado_obitos
pc = [100 * m / t for m, t in zip(ser.capital_moto, cap_tot)]
fig, ax = plt.subplots(figsize=(W, H))
ax.plot(anos, pe, "-o", color=NAVY, lw=2, ms=4.5, label="Estado de São Paulo")
ax.plot(anos, pc, "-o", color=ROXO, lw=2, ms=4.5, label="Município de São Paulo")
for xs, ys, c in ((anos, pe, NAVY), (anos, pc, ROXO)):
    for i in (0, 10, 11):
        ax.text(xs[i], list(ys)[i] + (0.9 if c == ROXO else -1.9), br(list(ys)[i]) + "%", ha="center", fontsize=8.6, color=c)
ax.set_xticks(anos); ax.set_ylim(25, 52)
ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, p: f"{v:.0f}%"))
ax.set_ylabel("participação dos motociclistas\nno total de óbitos no trânsito")
ax.legend(loc="upper left", ncol=2, bbox_to_anchor=(0, 1.1))
nota(ax, "2026: janeiro a setembro")
salva(fig, "figura06_participacao.png")

# ------------------------------------------------------------- Figura 7 (letalidade)
s = ser[ser.ano >= 2019]
let = 100 * s.estado_moto / s.estado_vitimas_moto
fig, ax = plt.subplots(figsize=(W, H)); ax2 = ax.twinx()
ax.bar(s.ano, s.estado_vitimas_moto, color=CLARO, width=0.62, label="vítimas de motocicleta")
ax2.plot(s.ano, let, "-o", color=ROXO, lw=2.2, ms=5, label="letalidade (%)")
for x_, v in zip(s.ano, let):
    ax2.text(x_, v + 0.16, br(v, 2) + "%", ha="center", fontsize=8.6, color=ROXO)
ax.set_ylim(0, 100000); ax2.set_ylim(0, 4.5); ax.yaxis.set_major_formatter(milhar)
ax2.spines["right"].set_visible(True); ax2.grid(False)
ax.set_ylabel("vítimas de motocicleta"); ax2.set_ylabel("letalidade (%)", color=ROXO)
ax2.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, p: br(v, 1)))
ax.set_xticks(s.ano)
h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, loc="upper left", ncol=2, bbox_to_anchor=(0, 1.1))
nota(ax, "2026: janeiro a setembro")
salva(fig, "figura07_letalidade.png")

# ------------------------------------------------------------- Figura 8 (turno)
_t = pd.read_csv(os.path.join(PROC, "infosiga_turno_moto.csv"), sep=";").set_index("turno")
_t = _t.loc[["MANHA", "TARDE", "NOITE", "MADRUGADA"]]
tr = pd.DataFrame({"t": ["Manhã", "Tarde", "Noite", "Madrugada"], "v": _t.vitimas.values, "o": _t.obitos.values})
tr["pv"] = 100 * tr.v / tr.v.sum(); tr["po"] = 100 * tr.o / tr.o.sum(); tr["l"] = 100 * tr.o / tr.v
fig, ax = plt.subplots(figsize=(W, H)); ax2 = ax.twinx()
x = np.arange(4)
ax.bar(x - 0.19, tr.pv, 0.36, color=CLARO, label="% das vítimas")
ax.bar(x + 0.19, tr.po, 0.36, color=NAVY, label="% dos óbitos")
ax2.plot(x, tr.l, "-o", color=ROXO, lw=2.2, ms=5, label="letalidade (%)")
for xi, v in zip(x, tr.l):
    ax2.text(xi, v + 0.55, br(v, 2) + "%", ha="center", fontsize=8.8, color=ROXO, bbox=dict(fc="white", ec="none", pad=1.2, alpha=0.9))
ax.set_xticks(x, tr.t); ax.set_ylim(0, 45); ax2.set_ylim(0, 11)
ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, p: f"{v:.0f}%"))
ax2.spines["right"].set_visible(True); ax2.grid(False)
ax2.set_ylabel("letalidade (%)", color=ROXO); ax.set_ylabel("distribuição por turno")
h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, loc="upper left", ncol=3, bbox_to_anchor=(0, 1.1))
salva(fig, "figura08_turno.png")
print(tr)

# ------------------------------------------------------------- Figura 9 (frota)
f = abc.sort_values("frota_pct")
fig, ax = plt.subplots(figsize=(W, H))
ax.barh(f.nome, f.frota_pct, color=NAVY, height=0.6)
for yi, v in enumerate(f.frota_pct):
    ax.text(v + 0.3, yi, br(v) + "%", va="center", fontsize=9.5)
ax.axvline(MEDIA_EST, color=ROXO, ls=(0, (4, 3)), lw=1.4)
ax.text(MEDIA_EST + 0.3, -0.45, "média estadual: " + br(MEDIA_EST) + "%", color=ROXO, fontsize=9)
ax.grid(axis="x"); ax.grid(axis="y", visible=False); ax.tick_params(axis="y", length=0)
ax.set_xlim(0, 30); ax.set_xlabel("% de motocicletas na frota ativa")
salva(fig, "figura11_frota_moto.png")

# ------------------------------------------------------------- dispersões
desl = {"Diadema": (8, -14), "Mauá": (8, 6), "Rio Grande da Serra": (8, 6), "Santo André": (8, 6),
        "São Bernardo do Campo": (-10, -15), "Ribeirão Pires": (8, -14), "São Caetano do Sul": (-10, 8)}
def disp(x, y, xl, yl, nome, tam=None, xfmt=None, legenda_tam=None, extra=None):
    fig, ax = plt.subplots(figsize=(W, H)); ax.grid(axis="both")
    sz = 60 if tam is None else 25 + (tam - tam.min()) / (tam.max() - tam.min()) * 360
    ax.scatter(x, y, s=sz, color=NAVY, alpha=0.9, edgecolor="white", linewidth=1, zorder=3)
    for xi, yi, n in zip(x, y, abc.nome):
        dx, dy = (extra or {}).get(n, desl[n])
        ax.annotate(n, (xi, yi), xytext=(dx, dy), textcoords="offset points", fontsize=9,
                    ha="right" if dx < 0 else "left")
    b = np.polyfit(x, y, 1); xs = np.linspace(x.min(), x.max(), 50)
    r = stats.pearsonr(x, y)[0]; rho = stats.spearmanr(x, y)[0]
    ax.plot(xs, np.polyval(b, xs), color=ROXO, ls=(0, (4, 3)), lw=1.5,
            label=f"tendência linear (r = {br(r, 2)}; ρ = {br(rho, 2)}; n = 7)")
    ax.set_xlabel(xl); ax.set_ylabel(yl)
    if xfmt: ax.xaxis.set_major_formatter(xfmt)
    ax.legend(loc="upper right", bbox_to_anchor=(1, 1.1))
    if legenda_tam: nota(ax, legenda_tam)
    pad = (x.max() - x.min()) * 0.12; ax.set_xlim(x.min() - pad, x.max() + pad)
    salva(fig, nome)
disp(abc.renda22, abc.frota_pct, "rendimento médio do responsável pelo domicílio, 2022 (R$)", "% de motocicletas na frota ativa",
     "figura12_renda_frota.png", xfmt=milhar)
disp(abc.ivs2010, abc.frota_pct, "Índice de Vulnerabilidade Social, 2010", "% de motocicletas na frota ativa",
     "figura13_ivs_frota.png", extra={"São Caetano do Sul": (8, 6), "Rio Grande da Serra": (-8, 8), "São Bernardo do Campo": (-8, -14), "Ribeirão Pires": (-8, -4)}, xfmt=matplotlib.ticker.FuncFormatter(lambda v, p: br(v, 2)))
disp(abc.renda22, abc.pct_ear, "rendimento médio do responsável pelo domicílio, 2022 (R$)",
     "% com atividade remunerada entre\nos habilitados para motocicleta", "figura14_renda_ear.png",
     tam=abc.frota_pct, xfmt=milhar, extra={"Ribeirão Pires": (-6, 8), "São Bernardo do Campo": (8, -15), "Rio Grande da Serra": (8, -14), "São Caetano do Sul": (-10, 8)}, legenda_tam="tamanho do círculo: % de motocicletas na frota ativa")

# ------------------------------------------------------------- Figura 13 (ocorrência x residência)
_o = simabc[simabc.serie == "moto_oco"].groupby("mun").obitos.sum(); _r = simabc[simabc.serie == "moto_res"].groupby("mun").obitos.sum()
_ord = ["SANTO ANDRE", "SAO BERNARDO DO CAMPO", "SAO CAETANO DO SUL", "DIADEMA", "MAUA", "RIBEIRAO PIRES", "RIO GRANDE DA SERRA"]
m = pd.DataFrame({"n": ["Santo André", "São Bernardo\ndo Campo", "São Caetano\ndo Sul", "Diadema", "Mauá",
                        "Ribeirão\nPires", "Rio Grande\nda Serra"],
                  "oc": [int(_o[k]) for k in _ord], "re": [int(_r[k]) for k in _ord]})
fig, ax = plt.subplots(figsize=(W, H)); x = np.arange(7)
ax.bar(x - 0.19, m.oc, 0.36, color=NAVY, label=f"por local de ocorrência (total {m.oc.sum()})")
ax.bar(x + 0.19, m.re, 0.36, color=ROXO, label=f"por local de residência (total {m.re.sum()})")
for xi, o, r in zip(x, m.oc, m.re):
    ax.text(xi - 0.19, o + 3, o, ha="center", fontsize=8.6); ax.text(xi + 0.19, r + 3, r, ha="center", fontsize=8.6)
ax.set_xticks(x, m.n, fontsize=9.3); ax.set_ylim(0, 330)
ax.set_ylabel("óbitos de motociclistas, 2015 a 2025")
ax.legend(loc="upper right")
salva(fig, "figura15_ocorrencia_residencia.png")
exec(open(os.path.join(os.path.dirname(__file__), "10b_figuras_tipologia.py"), encoding="utf8").read())
print("ok")
