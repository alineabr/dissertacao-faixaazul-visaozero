"""Moldura de mapa no padrão do projeto de Cotia (FDTE), adaptada à dissertação.
Título em faixa superior, mapa à esquerda com coordenadas UTM na moldura,
painel à direita com legenda, norte e escala, e bloco de créditos.
SIRGAS 2000 / UTM 23S (EPSG:31983)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon as MPoly, Circle, Patch, Ellipse
from matplotlib.lines import Line2D
import numpy as np

plt.rcParams.update({"font.family": "Liberation Sans"})
CRS = 31983
FUNDO = "#E4E2DE"      # fundo do mapa (como o Google Road claro sem rótulos)
MUN = "#EEECE8"        # municípios
CAPITAL = "#D6D0C8"
BORDA = "#FFFFFF"
NAVY, ROXO, VERMELHO = "#1F4E79", "#7030A0", "#C8102E"
TXT = "#222222"; CINZA = "#5F5F5F"
LARANJAS = ["#FEF0E1", "#FDCB97", "#FB9B4F", "#E8622A", "#A63C14"]

W_CM, H_CM = 24, 15.3


def moldura(titulo, subtitulo="Faixa Azul | Dissertação PPGPGT-UFABC"):
    fig = plt.figure(figsize=(W_CM / 2.54, H_CM / 2.54), dpi=300)
    fig.patch.set_facecolor("white")
    # contorno externo e faixa de título
    fig.add_artist(Rectangle((0.004, 0.006), 0.992, 0.988, transform=fig.transFigure,
                             fill=False, lw=1.1, ec="#444444"))
    fig.add_artist(Line2D([0.004, 0.996], [0.938, 0.938], transform=fig.transFigure, lw=1.1, color="#444444"))
    fig.text(0.012, 0.966, titulo.upper(), fontsize=8.6, weight="bold", va="center", color=TXT)
    fig.text(0.988, 0.966, subtitulo, fontsize=6.2, va="center", ha="right", color=CINZA)
    ax = fig.add_axes([0.012, 0.018, 0.722, 0.912])
    ax.set_facecolor(FUNDO)
    for s in ax.spines.values():
        s.set_linewidth(1.0); s.set_color("#444444")
    leg = fig.add_axes([0.744, 0.288, 0.244, 0.642]); _caixa(leg)
    esc = fig.add_axes([0.744, 0.172, 0.244, 0.106]); _caixa(esc)
    cred = fig.add_axes([0.744, 0.018, 0.244, 0.144]); _caixa(cred)
    leg.text(0.05, 0.965, "LEGENDA", fontsize=7.6, weight="bold", va="top", transform=leg.transAxes)
    return fig, ax, leg, esc, cred


def _caixa(a):
    a.set_xticks([]); a.set_yticks([]); a.set_xlim(0, 1); a.set_ylim(0, 1)
    for s in a.spines.values():
        s.set_linewidth(0.8); s.set_color("#777777")


def coordenadas(ax, passo):
    x0, x1 = ax.get_xlim(); y0, y1 = ax.get_ylim()
    xs = np.arange(np.ceil(x0 / passo) * passo, x1, passo)
    ys = np.arange(np.ceil(y0 / passo) * passo, y1, passo)
    xs = xs[(xs > x0 + 0.06 * (x1 - x0)) & (xs < x1 - 0.03 * (x1 - x0))]   # evita rótulos colados nos cantos
    ys = ys[(ys > y0 + 0.06 * (y1 - y0)) & (ys < y1 - 0.03 * (y1 - y0))]
    ax.set_xticks(xs); ax.set_yticks(ys)
    ax.set_xticklabels([f"{v:.0f}" for v in xs], fontsize=4.6, color=CINZA)
    ax.set_yticklabels([f"{v:.0f}" for v in ys], fontsize=4.6, color=CINZA, rotation=90, va="center")
    ax.tick_params(direction="in", length=3, width=0.6, pad=-9, colors="#444444")
    for t in ax.get_xticklabels():
        t.set_y(0.012)
    ax.tick_params(axis="x", pad=-8); ax.tick_params(axis="y", pad=-8)
    ax.grid(False)
    ax.xaxis.set_zorder(60); ax.yaxis.set_zorder(60)   # rótulos da grade sempre acima das camadas


class Legenda:
    """Monta a legenda de cima para baixo, como no QGIS."""
    def __init__(self, a):
        self.a, self.y = a, 0.885

    def grupo(self, nome):
        self.a.text(0.05, self.y, nome, fontsize=6.4, weight="bold", va="center", transform=self.a.transAxes)
        self.y -= 0.052

    def item(self, rotulo, tipo="poly", fc="#ccc", ec="none", lw=0.6, ls="-", ms=3, marker="o", casing=None):
        a, y = self.a, self.y
        if tipo == "poly":
            a.add_patch(Rectangle((0.05, y - 0.016), 0.085, 0.034, fc=fc, ec=ec, lw=lw, transform=a.transAxes))
        elif tipo == "linha":
            if casing:
                a.add_line(Line2D([0.05, 0.135], [y, y], color=casing, lw=lw + 1.2, transform=a.transAxes, solid_capstyle="butt"))
            a.add_line(Line2D([0.05, 0.135], [y, y], color=fc, lw=lw, ls=ls, transform=a.transAxes, solid_capstyle="butt"))
        elif tipo == "ponto":
            a.plot([0.0925], [y], marker=marker, ms=ms, color=fc, mec=ec, mew=0.4, transform=a.transAxes)
        a.text(0.17, y, rotulo, fontsize=5.8, va="center", transform=a.transAxes)
        self.y -= 0.048

    def espaco(self, d=0.02):
        self.y -= d


def norte_escala(esc, ax, comp_km, escala_aprox=True):
    # norte no estilo do projeto (seta bipartida dentro de círculo)
    cx, cy, r = 0.13, 0.46, 0.25
    pos = esc.get_position(); asp = (pos.height * H_CM) / (pos.width * W_CM)
    esc.add_patch(Ellipse((cx, cy), 2 * r * 0.62 * asp, 2 * r * 0.62, fill=False, lw=0.8, ec="black", transform=esc.transAxes))
    esc.add_patch(MPoly([[cx, cy + r * 1.05], [cx - r * 0.42 * asp, cy - r * 0.75], [cx, cy - r * 0.35]],
                        closed=True, fc="black", ec="black", lw=0.5, transform=esc.transAxes))
    esc.add_patch(MPoly([[cx, cy + r * 1.05], [cx + r * 0.42 * asp, cy - r * 0.75], [cx, cy - r * 0.35]],
                        closed=True, fc="#BBBBBB", ec="black", lw=0.5, transform=esc.transAxes))
    # barra de escala em metros reais
    x0, x1 = ax.get_xlim()
    larg_ax = ax.get_position(original=True).width * W_CM  # cm de mapa
    m_por_cm = (x1 - x0) / larg_ax
    larg_cm_esc = esc.get_position().width * W_CM
    frac = (comp_km * 1000 / m_por_cm) / larg_cm_esc
    bx, by, bh = 0.34, 0.50, 0.11
    for i in range(2):
        esc.add_patch(Rectangle((bx + i * frac / 2, by), frac / 2, bh, fc="black" if i == 0 else "white",
                                ec="black", lw=0.6, transform=esc.transAxes))
    for v, xx in [(0, bx), (comp_km / 2, bx + frac / 2), (comp_km, bx + frac)]:
        lab = f"{v:g}" + (" km" if v == comp_km else "")
        esc.text(xx, by + bh + 0.07, lab, fontsize=5.4, ha="center", transform=esc.transAxes)
    if escala_aprox:
        den = m_por_cm * 100 * (W_CM / 16.0)  # escala na impressão a 16 cm de largura
        esc.text(bx - 0.02, 0.2, f"Escala aproximada 1:{den:,.0f}".replace(",", "."),
                 fontsize=5.0, transform=esc.transAxes)


def creditos(cred, fontes):
    import textwrap
    txt = ("Elaboração: Aline Conceição Abrantes da Silva, 2026.\n"
           + textwrap.fill(f"Fontes: {fontes}", 62) + "\nSIRGAS 2000 / UTM 23S (EPSG:31983).")
    cred.text(0.04, 0.93, txt, fontsize=4.9, va="top", transform=cred.transAxes, wrap=True, linespacing=1.35)


def rotulo(ax, x, y, s, size=5.2, cor="#555555", peso="normal", halo=True, **kw):
    import matplotlib.patheffects as pe
    t = ax.text(x, y, s, fontsize=size, color=cor, weight=peso, ha="center", va="center", **kw)
    if halo:
        t.set_path_effects([pe.withStroke(linewidth=1.6, foreground="white")])
    return t


def enquadrar(ax, bounds):
    """Ajusta a extensão ao formato do quadro, sem deformar e sem sobras."""
    # posição original do quadro: depois de um plot do geopandas (aspect "equal") get_position() devolve
    # o quadro encolhido, o que esticava o mapa na horizontal ao voltar para aspect "auto"
    pos = ax.get_position(original=True); ar = (pos.width * W_CM) / (pos.height * H_CM)
    xmin, ymin, xmax, ymax = bounds; w, h = xmax - xmin, ymax - ymin
    cx, cy = (xmin + xmax) / 2, (ymin + ymax) / 2
    if w / h < ar: w = h * ar
    else: h = w / ar
    ax.set_xlim(cx - w / 2, cx + w / 2); ax.set_ylim(cy - h / 2, cy + h / 2)
    ax.set_aspect("auto"); ax.set_xlabel(""); ax.set_ylabel("")
    return (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)


# ---------------------------------------------------------------------- moldura com ampliação (modelo do projeto)
from matplotlib.patches import ConnectionPatch
OV_POS = [0.012, 0.018, 0.300, 0.912]      # visão geral, à esquerda
ZM_POS = [0.322, 0.018, 0.412, 0.912]      # ampliação, à direita
IN_POS = [0.505, 0.030, 0.222, 0.300]      # quadro de ampliação embutido (mapas metropolitanos)


def _quadro_mapa(fig, pos):
    a = fig.add_axes(pos); a.set_facecolor(FUNDO)
    for s in a.spines.values():
        s.set_linewidth(1.0); s.set_color("#444444")
    return a


def moldura_zoom(titulo, subtitulo="Faixa Azul | Dissertação PPGPGT-UFABC"):
    """Visão geral à esquerda, ampliação à direita, painel de legenda, escala e créditos (como no modelo)."""
    fig, ax, leg, esc, cred = moldura(titulo, subtitulo)
    ax.remove()
    ov = _quadro_mapa(fig, OV_POS); zm = _quadro_mapa(fig, ZM_POS)
    return fig, ov, zm, leg, esc, cred


def quadro_embutido(fig):
    a = _quadro_mapa(fig, IN_POS); a.set_zorder(30)
    for s in a.spines.values(): s.set_linewidth(0.9)
    return a


def janela(cx, cy, largura, pos):
    """Extensão com o formato exato do quadro (pos em frações da figura), centrada em (cx, cy)."""
    ar = (pos[2] * W_CM) / (pos[3] * H_CM)
    return (cx - largura / 2, cy - largura / ar / 2, cx + largura / 2, cy + largura / ar / 2)


def ligar(fig, a_ref, a_dest, ext_dest, cantos="direita"):
    """Desenha o retângulo da ampliação no quadro de referência e as linhas de chamada até o quadro ampliado."""
    x0, y0, x1, y1 = ext_dest
    a_ref.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec="#111111", lw=0.9, ls=(0, (3, 2)), zorder=40))
    if cantos == "direita":     # retângulo à esquerda do quadro ampliado
        pares = [((x1, y1), (0, 1)), ((x1, y0), (0, 0))]
    else:                       # quadro embutido abaixo e à direita do retângulo
        pares = [((x1, y1), (1, 1)), ((x0, y0), (0, 0))]
    for (xa, ya), (fx_, fy_) in pares:
        cp = ConnectionPatch(xyA=(xa, ya), coordsA=a_ref.transData, xyB=(fx_, fy_), coordsB=a_dest.transAxes,
                             color="#111111", lw=0.6, ls=(0, (3, 2)), zorder=35)
        fig.add_artist(cp)


def rotulo_quadro(a, texto, embaixo=False):
    a.text(0.015, 0.015 if embaixo else 0.985, texto, transform=a.transAxes, fontsize=5.4, weight="bold", va="bottom" if embaixo else "top", ha="left", color="#222222",
           zorder=50, bbox=dict(boxstyle="square,pad=0.35", fc="white", ec="#777777", lw=0.5))
