"""projeto_qgis.py: monta qgis/dissertacao_faixa_azul_mapas.qgz a partir das camadas de qgis/camadas, com a simbologia
e os layouts de impressão (24 x 15,3 cm) da série cartográfica da dissertação: mesmas extensões, quadros de visão geral
e de ampliação com retângulo e linhas de chamada, quadros embutidos, legenda, norte, escala, grade e créditos, nas mesmas
posições de mapas.py / estilo_cotia.py. Grava também os estilos (.qml e .sld) e exporta cada layout em PDF e PNG (300 dpi).

Exige PyQGIS (QGIS 3.28 ou superior). Ordem: mapas.py, exporta_camadas.py e este script. Exemplo:
    QT_QPA_PLATFORM=offscreen python3 projeto_qgis.py
No Windows/macOS, rode pelo Python do QGIS (OSGeo4W Shell ou o console Python do QGIS, com exec(open(...).read())).
"""
import json, os, sys, textwrap
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from qgis.core import *
from qgis.PyQt.QtGui import QColor, QFont, QPolygonF
from qgis.PyQt.QtCore import Qt, QPointF

if not QgsApplication.instance():
    _app = QgsApplication([], False); _app.initQgis()

AQUI = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
Q = os.path.abspath(os.path.join(AQUI, "..", "..", "..", "qgis"))
CAM, EST, EXP = (os.path.join(Q, d) for d in ("camadas", "estilos", "layouts_exportados"))
for d in (EST, EXP): os.makedirs(d, exist_ok=True)
EXT = json.load(open(os.path.join(Q, "extensoes_mapas.json")))
PAR = json.load(open(os.path.join(Q, "parametros_mapas.json")))
ROTULOS_AV, TOT_OBITOS, MZ_XY, QUEBRAS, TAXA_RMSP = PAR["rotulos_av"], PAR["tot_obitos"], PAR["mz"], PAR["quebras_kernel"], PAR["taxa_rmsp"]

PT = 0.3528                       # 1 pt em mm (as espessuras de mapas.py estão em pontos)
FONTE = "Liberation Sans"
NAVY, ROXO, TXT, CINZA, VERMELHO = "#1F4E79", "#7030A0", "#222222", "#5F5F5F", "#C8102E"
FUNDO, MUN, CAPITAL = "#E4E2DE", "#EEECE8", "#D6D0C8"
LARANJAS = ["#FEF0E1", "#FDCB97", "#FB9B4F", "#E8622A", "#A63C14"]
AZUIS = ["#E8F0F7", "#BCD2E6", "#86AECF", "#4F80AE", "#1F4E79"]
PW, PH = 240.0, 153.0             # página = figura da dissertação (24 x 15,3 cm)

P = QgsProject.instance(); P.clear()
P.setCrs(QgsCoordinateReferenceSystem("EPSG:31983")); P.setTitle("Dissertação Faixa Azul: mapas")
P.writeEntry("Paths", "/Absolute", False)
root = P.layerTreeRoot()

# ------------------------------------------------------------------ símbolos
def fill(cor, borda="white", bw_pt=0.0, alpha=1.0):
    s = QgsFillSymbol.createSimple({"color": cor, "outline_color": borda if bw_pt else "0,0,0,0",
                                    "outline_width": str(bw_pt * PT), "outline_style": "solid" if bw_pt else "no"})
    s.setOpacity(alpha); return s

def linha(cor, lw_pt, dash=None):
    s = QgsLineSymbol.createSimple({"line_color": cor, "line_width": str(lw_pt * PT), "capstyle": "flat"})
    if dash:
        sl = s.symbolLayer(0); sl.setUseCustomDashPattern(True); sl.setCustomDashVector(dash); sl.setCustomDashPatternUnit(QgsUnitTypes.RenderMillimeters)
    return s

def com_contorno(fundo, lw_f, frente, lw_b, dash=None):
    """Linha com casing: duas camadas de símbolo renderizadas em passes distintos (como as duas chamadas de plot)."""
    s = linha(fundo, lw_f); s.symbolLayer(0).setRenderingPass(0)
    tmp = linha(frente, lw_b, dash); f = tmp.symbolLayer(0).clone(); f.setRenderingPass(1); s.appendSymbolLayer(f)
    return s

def ponto(cor, diam_pt, alpha=1.0):
    s = QgsMarkerSymbol.createSimple({"name": "circle", "color": cor, "outline_style": "no", "size": str(diam_pt * PT)})
    s.setOpacity(alpha); return s

def simples(v, sym, niveis=False):
    r = QgsSingleSymbolRenderer(sym); r.setUsingSymbolLevels(niveis); v.setRenderer(r)

def categorias(v, campo, pares):
    v.setRenderer(QgsCategorizedSymbolRenderer(campo, [QgsRendererCategory(val, sym, rot) for val, sym, rot in pares]))

def rotulos(v, expr, size, cor, bold=False, halo=True, filtro=None, gerador=None, entrelinhas=1.0):
    tf = QgsTextFormat(); f = QFont(FONTE); f.setBold(bold); tf.setFont(f); tf.setSize(size); tf.setColor(QColor(cor))
    if halo:
        b = QgsTextBufferSettings(); b.setEnabled(True); b.setSize(0.8 * PT); b.setSizeUnit(QgsUnitTypes.RenderMillimeters)
        b.setColor(QColor("white")); tf.setBuffer(b)
    tf.setLineHeight(entrelinhas)
    pl = QgsPalLayerSettings(); pl.fieldName = expr; pl.isExpression = True; pl.setFormat(tf)
    pl.multilineAlign = Qgis.LabelMultiLineAlignment.Center
    if gerador:   # ponto de rótulo calculado no desenho (ex.: parte visível do município na ampliação)
        pl.geometryGeneratorEnabled = True; pl.geometryGeneratorType = Qgis.GeometryType.Point; pl.geometryGenerator = gerador
    pl.placement = Qgis.LabelPlacement.OverPoint; pl.quadOffset = Qgis.LabelQuadrantPosition.Over
    ps = pl.placementSettings(); ps.setOverlapHandling(Qgis.LabelOverlapHandling.AllowOverlapAtNoCost); ps.setAllowDegradedPlacement(True)
    pl.setPlacementSettings(ps)
    if filtro:
        pl.dataDefinedProperties().setProperty(QgsPalLayerSettings.Show, QgsProperty.fromExpression(filtro))
    v.setLabeling(QgsVectorLayerSimpleLabeling(pl)); v.setLabelsEnabled(True)

def camada(arquivo, nome, grupo, estilo):
    v = QgsVectorLayer(os.path.join(CAM, arquivo + ".shp"), nome, "ogr"); assert v.isValid(), arquivo
    v.setProviderEncoding("UTF-8"); P.addMapLayer(v, False); grupo.addLayer(v)
    estilo(v)
    return v

# estilos de referência (iguais em todos os mapas)
def st_entorno(v): simples(v, fill("#E9E7E3", "white", 0.5))
def st_rm(v): simples(v, fill(MUN, "white", 0.9))
def st_rodest(v): s = linha("#FFFFFF", 0.45); s.setOpacity(0.9); simples(v, s)
def st_rodfed(v): simples(v, com_contorno("#A9A49C", 1.7, "#FFFFFF", 0.9), True)
def st_ferro(v): simples(v, com_contorno("#6E6259", 1.5, "#FFFFFF", 0.6, dash=[3.7 * 0.6 * PT, 1.6 * 0.6 * PT]), True)
def st_area(v): simples(v, fill("#FBF8F4"))
def st_limites(v): simples(v, QgsFillSymbol([QgsSimpleLineSymbolLayer(QColor("#8A847C"), 0.6 * PT)]))
def st_abc(cor, lw):
    return lambda v: simples(v, QgsFillSymbol([QgsSimpleLineSymbolLayer(QColor(cor), lw * PT)]))

def salva_estilo(v, prefixo):
    import re, unicodedata
    slug = re.sub(r"[^a-z0-9]+", "_", unicodedata.normalize("NFKD", v.name()).encode("ascii", "ignore").decode().lower()).strip("_")[:60]
    base = os.path.join(EST, f"{prefixo}__{slug}")
    v.saveNamedStyle(base + ".qml"); v.saveSldStyle(base + ".sld")

# ------------------------------------------------------------------ layout: utilitários (coordenadas em mm, origem no topo)
def mm(x, y): return QgsLayoutPoint(x, y, QgsUnitTypes.LayoutMillimeters)
def sz(w, h): return QgsLayoutSize(w, h, QgsUnitTypes.LayoutMillimeters)

def fx(frac): return frac * PW
def fy(frac): return (1 - frac) * PH            # fração vertical da figura (de baixo) -> mm do topo

def rotulo_layout(lay, s, x, y, w, h, size, bold=False, cor=TXT, ha=Qt.AlignLeft, va=Qt.AlignVCenter, nome=None, lh=1.0):
    lb = QgsLayoutItemLabel(lay); lb.setText(s)
    tf = QgsTextFormat(); f = QFont(FONTE); f.setBold(bold); tf.setFont(f); tf.setSize(size); tf.setColor(QColor(cor)); tf.setLineHeight(lh)
    lb.setTextFormat(tf); lb.setHAlign(ha); lb.setVAlign(va); lb.setMargin(0)
    lb.attemptMove(mm(x, y)); lb.attemptResize(sz(w, h)); lay.addLayoutItem(lb)
    if nome: lb.setId(nome)
    return lb

def retangulo(lay, x, y, w, h, fc="0,0,0,0", ec="#444444", lw_pt=0.0, nome=None):
    r = QgsLayoutItemShape(lay); r.setShapeType(QgsLayoutItemShape.Rectangle)
    r.setSymbol(QgsFillSymbol.createSimple({"color": fc, "outline_color": ec, "outline_width": str(lw_pt * PT),
                                           "outline_style": "solid" if lw_pt else "no", "joinstyle": "miter"}))
    r.attemptMove(mm(x, y)); r.attemptResize(sz(w, h)); lay.addLayoutItem(r)
    if nome: r.setId(nome)
    return r

def elipse(lay, x, y, w, h, fc, ec="none", lw_pt=0.0):
    r = QgsLayoutItemShape(lay); r.setShapeType(QgsLayoutItemShape.Ellipse)
    r.setSymbol(QgsFillSymbol.createSimple({"color": fc, "outline_color": ec if lw_pt else "0,0,0,0",
                                           "outline_width": str(lw_pt * PT), "outline_style": "solid" if lw_pt else "no"}))
    r.attemptMove(mm(x, y)); r.attemptResize(sz(w, h)); lay.addLayoutItem(r); return r

def polilinha(lay, pts, cor, lw_pt, dash=None):
    it = QgsLayoutItemPolyline(QPolygonF([QPointF(a, b) for a, b in pts]), lay)
    it.setSymbol(linha(cor, lw_pt, dash)); lay.addLayoutItem(it); return it

def poligono(lay, pts, fc, ec="#000000", lw_pt=0.5):
    it = QgsLayoutItemPolygon(QPolygonF([QPointF(a, b) for a, b in pts]), lay)
    it.setSymbol(QgsFillSymbol.createSimple({"color": fc, "outline_color": ec, "outline_width": str(lw_pt * PT)}))
    lay.addLayoutItem(it); return it

class Caixa:
    """Quadro do painel direito; converte frações do quadro (como em estilo_cotia.py) em mm da página."""
    def __init__(self, lay, rect):
        self.lay = lay; x0, y0, w, h = rect
        self.X, self.Y, self.W, self.H = fx(x0), fy(y0 + h), w * PW, h * PH
        retangulo(lay, self.X, self.Y, self.W, self.H, ec="#777777", lw_pt=0.8)
    def px(self, f): return self.X + f * self.W
    def py(self, f): return self.Y + (1 - f) * self.H

class Legenda:
    """Mesma sequência e espaçamento da classe Legenda de estilo_cotia.py (y em frações do quadro)."""
    def __init__(self, cx):
        self.c, self.y = cx, 0.885
        rotulo_layout(cx.lay, "LEGENDA", cx.px(0.05), cx.py(0.965), 50, 4, 7.6, True, va=Qt.AlignTop)
    def _txt(self, s, x, size, bold=False, cor=TXT):
        n = s.count("\n") + 1; h = 3.2 * n
        rotulo_layout(self.c.lay, s, self.c.px(x), self.c.py(self.y) - h / 2, self.c.W * (0.95 - x), h, size, bold, cor)
    def grupo(self, nome):
        self._txt(nome, 0.05, 6.4, True); self.y -= 0.052
    def item(self, rot, tipo="poly", fc="#ccc", ec=None, lw=0.6, ms=3, casing=None, dash=None, alpha=1.0):
        c, y = self.c, self.y
        if tipo == "poly":
            r = retangulo(c.lay, c.px(0.05), c.py(y + 0.018), 0.085 * c.W, 0.034 * c.H, fc="0,0,0,0" if fc == "none" else fc, ec=ec or fc, lw_pt=lw if ec else 0)
            if alpha < 1: r.setItemOpacity(alpha)
        elif tipo == "linha":
            pts = [(c.px(0.05), c.py(y)), (c.px(0.135), c.py(y))]
            if casing: polilinha(c.lay, pts, casing, lw + 1.2)
            polilinha(c.lay, pts, fc, lw, dash)
        elif tipo == "ponto":
            d = ms * PT; elipse(c.lay, c.px(0.0925) - d / 2, c.py(y) - d / 2, d, d, fc)
        self._txt(rot, 0.17, 5.8); self.y -= 0.048
    def espaco(self, d=0.02): self.y -= d
    def nota(self, s, yfrac, size=5.0, cor=CINZA, base=True):
        n = s.count("\n") + 1; h = 2.4 * n
        y = self.c.py(yfrac) - (h - 0.6 if base else h / 2)
        rotulo_layout(self.c.lay, s, self.c.px(0.05), y, self.c.W * 0.92, h, size, cor=cor, va=Qt.AlignBottom if base else Qt.AlignVCenter)

def legenda_base(L, ferro=True):
    L.item("Rodovias federais", "linha", fc="white", casing="#A9A49C", lw=0.8)
    L.item("Rodovias estaduais", "linha", fc="white", casing="#D8D5CF", lw=0.45)
    if ferro: L.item("Ferrovias", "linha", fc="#6E6259", lw=1.3)

def norte_escala(esc, mapa, ext, comp_km, frac_w=0.722):
    c = esc; asp = c.H / c.W
    cx, cy, r = 0.13, 0.46, 0.25
    d = 2 * r * 0.62 * c.H
    elipse(c.lay, c.px(cx) - d / 2, c.py(cy) - d / 2, d, d, "0,0,0,0", "#000000", 0.8)
    topo = (c.px(cx), c.py(cy + r * 1.05)); base_ = (c.px(cx), c.py(cy - r * 0.35))
    dx = r * 0.42 * asp * c.W
    poligono(c.lay, [topo, (c.px(cx) - dx, c.py(cy - r * 0.75)), base_], "#000000")
    poligono(c.lay, [topo, (c.px(cx) + dx, c.py(cy - r * 0.75)), base_], "#BBBBBB")
    # barra de escala vinculada ao mapa (dois segmentos, como na figura)
    sb = QgsLayoutItemScaleBar(c.lay); sb.setStyle("Single Box"); sb.setLinkedMap(mapa)
    sb.setUnits(QgsUnitTypes.DistanceKilometers); sb.setUnitLabel("km"); sb.setMapUnitsPerScaleBarUnit(1)
    sb.setNumberOfSegments(2); sb.setNumberOfSegmentsLeft(0); sb.setUnitsPerSegment(comp_km / 2)
    sb.setHeight(0.11 * c.H); sb.setBoxContentSpace(0); sb.setLabelBarSpace(0.6)
    tf = QgsTextFormat(); f = QFont(FONTE); tf.setFont(f); tf.setSize(5.4); sb.setTextFormat(tf)
    sb.setFillColor(QColor("black")); sb.setFillColor2(QColor("white")); sb.setLineWidth(0.6 * PT)
    sb.setSegmentSizeMode(QgsScaleBarSettings.SegmentSizeFixed)
    c.lay.addLayoutItem(sb); sb.update()
    sb.attemptMove(mm(c.px(0.34), c.py(0.50 + 0.11) - 2.6)); sb.setId("barra de escala")
    m_por_cm = (ext[2] - ext[0]) / (frac_w * PW / 10)
    den = m_por_cm * 100 * (PW / 160.0)
    rotulo_layout(c.lay, f"Escala aproximada 1:{den:,.0f}".replace(",", "."), c.px(0.32), c.py(0.2) - 2.0, 40, 2.4, 5.0, va=Qt.AlignBottom)

def creditos(cred, fontes):
    txt = ("Elaboração: Aline Conceição Abrantes da Silva, 2026.\n" + textwrap.fill(f"Fontes: {fontes}", 62)
           + "\nSIRGAS 2000 / UTM 23S (EPSG:31983).")
    rotulo_layout(cred.lay, txt, cred.px(0.04), cred.py(0.93), cred.W * 0.94, cred.H * 0.9, 4.9, va=Qt.AlignTop, lh=1.12)


# ======================================================================= quadros de mapa no layout
OV_POS, ZM_POS, IN_POS = [0.012, 0.018, 0.300, 0.912], [0.322, 0.018, 0.412, 0.912], [0.505, 0.030, 0.222, 0.300]
MAP_POS = [0.012, 0.018, 0.722, 0.912]
def ret_pos(pos): return fx(pos[0]), fy(pos[1] + pos[3]), pos[2] * PW, pos[3] * PH

def pagina(nome, titulo):
    lm = P.layoutManager()
    for l in [l for l in lm.printLayouts() if l.name() == nome]: lm.removeLayout(l)
    lay = QgsPrintLayout(P); lay.initializeDefaults(); lay.setName(nome)
    lay.pageCollection().pages()[0].setPageSize(sz(PW, PH)); lay.renderContext().setDpi(300)
    retangulo(lay, fx(0.004), fy(0.994), 0.992 * PW, 0.988 * PH, ec="#444444", lw_pt=1.1, nome="moldura")
    polilinha(lay, [(fx(0.004), fy(0.938)), (fx(0.996), fy(0.938))], "#444444", 1.1)
    rotulo_layout(lay, titulo.upper(), fx(0.012), fy(0.966) - 3, 225, 6, 8.6, True, nome="título")
    rotulo_layout(lay, "Faixa Azul | Dissertação PPGPGT-UFABC", fx(0.988) - 70, fy(0.966) - 3, 70, 6, 6.2, cor=CINZA, ha=Qt.AlignRight, nome="subtítulo")
    leg = Caixa(lay, (0.744, 0.288, 0.244, 0.642)); esc = Caixa(lay, (0.744, 0.172, 0.244, 0.106)); cred = Caixa(lay, (0.744, 0.018, 0.244, 0.144))
    lm.addLayout(lay)
    return lay, leg, esc, cred

def quadro(lay, pos, ext, camadas, ident, passo=None, fundo=FUNDO, moldura_pt=1.0, z=1):
    x, y, w, h = ret_pos(pos)
    mp = QgsLayoutItemMap(lay); mp.setId(ident); mp.attemptMove(mm(x, y)); mp.attemptResize(sz(w, h))
    mp.setBackgroundColor(QColor(fundo)); mp.setFrameEnabled(True); mp.setFrameStrokeColor(QColor("#444444")); mp.setFrameStrokeWidth(QgsLayoutMeasurement(moldura_pt * PT))
    mp.setLayers(camadas); mp.setKeepLayerSet(True); mp.setKeepLayerStyles(False)
    mp.setCrs(QgsCoordinateReferenceSystem("EPSG:31983")); mp.setExtent(QgsRectangle(*ext)); mp.setZValue(z)
    lay.addLayoutItem(mp)
    if passo:
        g = QgsLayoutItemMapGrid("coordenadas UTM", mp); mp.grids().addGrid(g)
        g.setStyle(QgsLayoutItemMapGrid.FrameAnnotationsOnly); g.setIntervalX(passo); g.setIntervalY(passo)
        g.setFrameStyle(QgsLayoutItemMapGrid.InteriorTicks); g.setFrameWidth(3 * PT); g.setFramePenSize(0.6 * PT); g.setFramePenColor(QColor("#444444"))
        g.setFrameSideFlags(QgsLayoutItemMapGrid.FrameLeft | QgsLayoutItemMapGrid.FrameBottom)
        g.setAnnotationEnabled(True); g.setAnnotationPrecision(0)
        tf = QgsTextFormat(); tf.setFont(QFont(FONTE)); tf.setSize(4.6); tf.setColor(QColor(CINZA)); g.setAnnotationTextFormat(tf)
        for lado in (QgsLayoutItemMapGrid.Top, QgsLayoutItemMapGrid.Right): g.setAnnotationDisplay(QgsLayoutItemMapGrid.HideAll, lado)
        for lado in (QgsLayoutItemMapGrid.Bottom, QgsLayoutItemMapGrid.Left): g.setAnnotationPosition(QgsLayoutItemMapGrid.InsideMapFrame, lado)
        g.setAnnotationDirection(QgsLayoutItemMapGrid.Horizontal, QgsLayoutItemMapGrid.Bottom)
        g.setAnnotationDirection(QgsLayoutItemMapGrid.VerticalDescending, QgsLayoutItemMapGrid.Left)
        g.setAnnotationFrameDistance(1.2)
    return mp

def rotulo_de_quadro(lay, pos, texto, embaixo=False, z=5):
    x, y, w, h = ret_pos(pos)
    lb = rotulo_layout(lay, texto, x + 0.015 * w, (y + h - 0.015 * h - 3.2) if embaixo else (y + 0.015 * h), 80, 3.2, 5.4, True)
    lb.setBackgroundEnabled(True); lb.setBackgroundColor(QColor("white")); lb.setFrameEnabled(True)
    lb.setFrameStrokeColor(QColor("#777777")); lb.setFrameStrokeWidth(QgsLayoutMeasurement(0.5 * PT)); lb.setMarginX(1.0); lb.setMarginY(0.4)
    lb.adjustSizeToText(); lb.setZValue(z)

def mapa_para_layout(pos, ext, X, Y):
    x, y, w, h = ret_pos(pos)
    return x + (X - ext[0]) / (ext[2] - ext[0]) * w, y + (ext[3] - Y) / (ext[3] - ext[1]) * h

def ampliacao(lay, mp_ref, pos_ref, ext_ref, mp_dest, pos_dest, ext_dest, modo="direita"):
    """Retângulo da ampliação (visão geral do QGIS, vinculada ao quadro ampliado) e linhas de chamada."""
    ov = QgsLayoutItemMapOverview("área ampliada", mp_ref); mp_ref.overviews().addOverview(ov); ov.setLinkedMap(mp_dest)
    sym = QgsFillSymbol.createSimple({"color": "0,0,0,0", "outline_color": "#111111", "outline_width": str(0.9 * PT), "outline_style": "dash"}); ov.setFrameSymbol(sym)
    x0, y0, x1, y1 = ext_dest; dx, dy, dw, dh = ret_pos(pos_dest)
    if modo == "direita": pares = [((x1, y1), (dx, dy)), ((x1, y0), (dx, dy + dh))]
    else: pares = [((x1, y1), (dx + dw, dy)), ((x0, y0), (dx, dy + dh))]
    for (X, Y), dest in pares:
        it = polilinha(lay, [mapa_para_layout(pos_ref, ext_ref, X, Y), dest], "#111111", 0.6, dash=[3 * 0.6 * PT, 2 * 0.6 * PT]); it.setZValue(3)

# ======================================================================= camadas
root = P.layerTreeRoot()
def ref_layers(grupo, area=False, limites=False, abc_cor="#444444", abc_lw=1.1, fino=False):
    k = 0.7 if fino else 1.0
    sub = grupo.addGroup("Referências")
    R = {}
    R["abc"] = camada("limite_abc", "Limite do ABC Paulista", sub, st_abc(abc_cor, abc_lw))
    if limites: R["lim"] = camada("municipios_rmsp", "Limites municipais", sub, st_limites)
    R["fer"] = camada("ferrovias", "Ferrovias", sub, lambda v: simples(v, com_contorno("#6E6259", 1.5 * k, "#FFFFFF", 0.6 * k, dash=[3.7 * 0.6 * PT, 1.6 * 0.6 * PT]), True))
    R["rf"] = camada("rodovias_federais", "Rodovias federais", sub, lambda v: simples(v, com_contorno("#A9A49C", 1.7 * k, "#FFFFFF", 0.9 * k), True))
    R["re"] = camada("rodovias_estaduais", "Rodovias estaduais", sub, lambda v: (simples(v, linha("#FFFFFF", 0.45 * k)), v.renderer().symbol().setOpacity(0.9)))
    if area: R["ar"] = camada("area_capital_abc", "Capital e ABC (fundo)", sub, st_area)
    R["rm"] = camada("municipios_rmsp", "Municípios da RMSP", sub, st_rm)
    R["ent"] = camada("municipios_entorno", "Municípios do entorno", sub, st_entorno)
    return R

def ordem_ref(R, com_lim=True, com_area=True):
    o = [R["abc"]] + ([R["lim"]] if com_lim and "lim" in R else []) + [R["fer"], R["rf"], R["re"]]
    return o + ([R["ar"]] if com_area and "ar" in R else []) + [R["rm"], R["ent"]]

GER_VISIVEL = "point_on_surface(intersection($geometry, buffer(@map_extent, -0.07 * (x_max(@map_extent) - x_min(@map_extent)))))"
def rot_mun(grupo, size, cor, filtro, nome, campo='"NM_MUN"', bold=False, halo=True, visivel=False):
    if visivel:   # rótulo na parte visível do município (como rotular(ext=...) em mapas.py)
        return camada("municipios_rmsp", nome, grupo, lambda v: (simples(v, fill("0,0,0,0")), rotulos(v, campo, size, cor, bold, halo, filtro, gerador=GER_VISIVEL)))
    return camada("rotulos_municipios", nome, grupo, lambda v: (simples(v, ponto("#000000", 0.0, 0.0)), rotulos(v, campo, size, cor, bold, halo, filtro)))

def pontos(arq, nome, grupo, cor, diam_pt, alpha=1.0, contorno=None, filtro=None, cats=None):
    def st(v):
        if cats: categorias(v, cats[0], [(val, ponto(c, diam_pt, alpha), r) for val, c, r in cats[1]])
        else:
            s = ponto(cor, diam_pt, alpha)
            if contorno: s.symbolLayer(0).setStrokeStyle(Qt.SolidLine); s.symbolLayer(0).setStrokeColor(QColor(contorno)); s.symbolLayer(0).setStrokeWidth(0.25 * PT)
            simples(v, s)
        if filtro: v.setSubsetString(filtro)
    return camada(arq, nome, grupo, st)

FEITOS = []
def registrar(lay, arquivo, camadas, pref):
    FEITOS.append((lay, arquivo, camadas, pref))

FASES = [("Piloto e 1ª expansão (2022)", "#0B2A4A"), ("2ª expansão (set. a dez. 2023)", "#2F6DB5"), ("3ª expansão (mar. a jul. 2024)", "#1A9A8B"),
         ("4ª expansão (set. e out. 2024)", "#E8822A"), ("ABC Paulista (Santo André e São Bernardo)", ROXO)]
HEX = ["#FDCB97", "#FB9B4F", "#E8622A", "#A63C14"]; HROT = ["1", "2", "3 a 4", "5 ou mais"]
FILTRO_AREA = "\"grupo\" IN ('ABC','Capital')"

def par(nome, titulo, chave, monta_ov, monta_zm, rot_zm, passo_zm, legenda, escala_km, fontes, arquivo, pref):
    lay, leg, esc, cred = pagina(nome, titulo); e = EXT[chave]
    g = root.addGroup(nome)
    gov, gzm = g.addGroup("Visão geral"), g.addGroup("Ampliação")
    lov, lzm = monta_ov(gov), monta_zm(gzm)
    mov = quadro(lay, OV_POS, e["visao_geral"], lov, "visão geral", 20000)
    mzm = quadro(lay, ZM_POS, e["ampliacao"], lzm, "ampliação", passo_zm)
    ampliacao(lay, mov, OV_POS, e["visao_geral"], mzm, ZM_POS, e["ampliacao"])
    rotulo_de_quadro(lay, OV_POS, "Visão geral"); rotulo_de_quadro(lay, ZM_POS, rot_zm)
    legenda(Legenda(leg)); norte_escala(esc, mzm, e["ampliacao"], escala_km, frac_w=ZM_POS[2]); creditos(cred, fontes)
    registrar(lay, arquivo, lov + lzm, pref)
    return lay, mzm

def leg_refs(L, abc=True, lim=True, ferro=True):
    L.espaco(); L.grupo("Referências")
    if abc: L.item("Limite do ABC Paulista", "linha", fc="#444444", lw=1.1)
    if lim: L.item("Limites municipais", "linha", fc="#8A847C", lw=0.6)
    legenda_base(L, ferro)

def fa_layer(grupo, diam, por_fase=False):
    if por_fase:
        return pontos("faixa_azul_tracado_pontos", "Faixa Azul por fase", grupo, None, diam, cats=("fase", [(i, c, n) for i, (n, c) in enumerate(FASES)]))
    return pontos("faixa_azul_tracado_pontos", "Logradouros com Faixa Azul (traçado pelos sinistros)", grupo, NAVY, diam)

# ---------------------------------------------------------------- Mapa 1
lay, leg, esc, cred = pagina("Mapa 1. Localização do ABC Paulista", "Localização do ABC Paulista na Região Metropolitana de São Paulo")
g = root.addGroup("Mapa 1. Localização do ABC Paulista")
r1 = rot_mun(g, 4.6, "#555555", "\"grupo\" <> 'ABC'", "Rótulos: demais municípios")
r2 = rot_mun(g, 4.4, "#FFFFFF", "\"grupo\" = 'ABC'", "Rótulos: ABC", bold=True, halo=False)
R = ref_layers(g)
loc = camada("municipios_rmsp", "RMSP: ABC, capital e demais", g, lambda v: categorias(v, "grupo", [("ABC", fill(NAVY, "white", 0.9), "ABC Paulista (sete municípios)"),
             ("Capital", fill(CAPITAL, "white", 0.9), "São Paulo (capital)"), ("RMSP", fill(MUN, "white", 0.9), "Demais municípios da RMSP")]))
ordem = [r1, r2, R["fer"], R["rf"], R["re"], loc, R["ent"]]
gi = g.addGroup("Quadro: Estado de São Paulo")
e_abc = camada("limite_abc", "ABC (quadro)", gi, lambda v: simples(v, fill(NAVY)))
e_rm = camada("limite_rmsp", "RMSP (quadro)", gi, lambda v: simples(v, fill(CAPITAL, "#444444", 0.5)))
e_sp = camada("municipios_estado_sp", "Municípios do Estado (quadro)", gi, lambda v: simples(v, fill("#E6E3DE", "white", 0.15)))
mp = quadro(lay, MAP_POS, EXT["mapa01"]["principal"], ordem, "mapa", 20000)
quadro(lay, IN_POS, EXT["mapa01"]["embutido"], [e_abc, e_rm, e_sp], "estado", None, fundo="#F7F6F3", moldura_pt=0.9, z=10)
rotulo_de_quadro(lay, IN_POS, "Estado de São Paulo", embaixo=True, z=11)
L = Legenda(leg); L.grupo("Região Metropolitana de São Paulo")
L.item("ABC Paulista (sete municípios)", fc=NAVY); L.item("São Paulo (capital)", fc=CAPITAL); L.item("Demais municípios da RMSP", fc=MUN, ec="#bbbbbb", lw=0.4)
L.espaco(); L.grupo("Infraestrutura de transporte"); legenda_base(L)
norte_escala(esc, mp, EXT["mapa01"]["principal"], 20); creditos(cred, "IBGE, malha municipal (2022); GeoSEADE, rodovias e ferrovias.")
registrar(lay, "mapa_1_localizacao_abc", ordem + [e_abc, e_rm, e_sp], "m1")

# ---------------------------------------------------------------- Mapa 2: expansão por fase
def m2_ov(gr):
    R = ref_layers(gr, area=True, limites=True, fino=True); return [fa_layer(gr, 0.5 ** 0.5, True)] + ordem_ref(R)
def m2_zm(gr):
    rr = rot_mun(gr, 5.0, "#333333", FILTRO_AREA, "Rótulos", visivel=True)
    R = ref_layers(gr, area=True, limites=True); return [rr, fa_layer(gr, 1.4 ** 0.5, True)] + ordem_ref(R)
def m2_leg(L):
    L.grupo("Logradouros com Faixa Azul,\npor fase de implantação")
    for n, c in FASES: L.item(n, "linha", fc=c, lw=1.8)
    leg_refs(L); L.nota("Traçado aproximado pelos sinistros\ngeorreferenciados em cada logradouro.", 0.05)
par("Mapa 2. Expansão da Faixa Azul por fase", "Expansão da Faixa Azul por fase de implantação, capital e ABC Paulista, 2022 a 2025", "mapa02",
    m2_ov, m2_zm, "Ampliação: rede da capital", 5000, m2_leg, 5, "CET-SP, histórico de implantações; Infosiga SP (out. 2026); IBGE (2022); GeoSEADE.",
    "mapa_2_expansao_faixa_azul", "m2")

# ---------------------------------------------------------------- Mapa 3: corredores do ABC
def m3_ov(gr):
    R = ref_layers(gr, area=True, limites=True, fino=True)
    abcfa = pontos("faixa_azul_tracado_pontos", "Corredores do ABC", gr, ROXO, 2.0 ** 0.5, filtro="\"fase\" = 4")
    return [abcfa, fa_layer(gr, 0.5 ** 0.5)] + ordem_ref(R)
def m3_zm(gr):
    rr = rot_mun(gr, 5.2, "#333333", None, "Rótulos", visivel=True)
    ob = pontos("obitos_moto_2019_2026", "Óbitos de motociclistas (2019 a 2026)", gr, VERMELHO, 5.0 ** 0.5, contorno="white")
    sn = pontos("sinistros_moto_abc_2019_2026", "Sinistros com motocicleta (2019 a 2026)", gr, "#8F857A", 1.0, 0.75)
    R = ref_layers(gr, area=True, limites=True)
    return [rr, ob, fa_layer(gr, 1.6 ** 0.5), R["abc"], R["lim"], R["fer"], R["rf"], R["re"], sn, R["ar"], R["rm"], R["ent"]]
def m3_leg(L):
    L.grupo("Sinistralidade de motociclistas\n(2019 a 2026)")
    L.item("Sinistro com motocicleta envolvida", "ponto", fc="#8F857A", ms=2.0); L.item("Óbito de motociclista", "ponto", fc=VERMELHO, ms=3.0)
    L.espaco(); L.grupo("Faixa Azul"); L.item("Logradouros com Faixa Azul (traçado\npelos sinistros georreferenciados)", "linha", fc=NAVY, lw=1.6)
    L.item("Corredores do ABC (visão geral)", "linha", fc=ROXO, lw=1.6)
    leg_refs(L); L.nota("2026: janeiro a setembro.", 0.05)
lay3, mz3 = par("Mapa 3. Corredores do ABC", "Corredores com Faixa Azul no ABC Paulista: sinistros e óbitos de motociclistas, 2019 a 2026", "mapa03",
                m3_ov, m3_zm, "Ampliação: Santo André e São Bernardo do Campo", 2000, m3_leg, 2,
                "Infosiga SP, microdados de sinistros e pessoas (out. 2026); IBGE (2022); GeoSEADE.", "mapa_3_corredores_abc", "m3")
for nome_av, (X, Y) in ROTULOS_AV.items():
    x, y = mapa_para_layout(ZM_POS, EXT["mapa03"]["ampliacao"], X, Y)
    lb = rotulo_layout(lay3, nome_av, x - 15, y - 1.6, 30, 3.2, 5.6, True, NAVY, ha=Qt.AlignHCenter); lb.setZValue(6)

# ---------------------------------------------------------------- Mapa 4: hexágonos
def hexes(gr, det):
    return camada("hexagonos_obitos_1km", "Óbitos por hexágono de 1 km (2022 a 2026)", gr,
                  lambda v: categorias(v, "classe", [(i, fill(c, "white", 0.15) if det else fill(c), r) for i, (c, r) in enumerate(zip(HEX, HROT))]))
def m4_ov(gr):
    rr = rot_mun(gr, 4.0, "#333333", FILTRO_AREA, "Rótulos")
    R = ref_layers(gr, area=True, limites=True, fino=True); return [rr, fa_layer(gr, 0.5 ** 0.5)] + ordem_ref(R)[:5] + [hexes(gr, False)] + ordem_ref(R)[5:]
def m4_zm(gr):
    rr = rot_mun(gr, 5.0, "#333333", FILTRO_AREA, "Rótulos", visivel=True)
    mz = camada("marco_zero", "Marco zero", gr, lambda v: simples(v, QgsMarkerSymbol.createSimple({"name": "cross", "color": "#222222", "outline_color": "#222222", "outline_width": str(0.8 * PT), "size": str(5 * PT)})))
    sc = camada("setor_central_16km", "Setor central (16 km)", gr, lambda v: (simples(v, QgsFillSymbol([QgsSimpleLineSymbolLayer(QColor("#222222"), 0.8 * PT, Qt.DotLine)])),))
    R = ref_layers(gr, area=True, limites=True); return [rr, mz, sc, fa_layer(gr, 1.4 ** 0.5)] + ordem_ref(R)[:5] + [hexes(gr, True)] + ordem_ref(R)[5:]
def m4_leg(L):
    L.grupo("Óbitos de motociclistas por\nhexágono de 1 km (2022 a 2026)")
    for c, r in zip(HEX, HROT): L.item(r, fc=c)
    L.espaco(); L.grupo("Faixa Azul"); L.item("Logradouros com Faixa Azul (traçado\npelos sinistros georreferenciados)", "linha", fc=NAVY, lw=1.6)
    L.espaco(); L.grupo("Referências"); L.item("Setor central (16 km a partir do marco zero)", "linha", fc="#222222", lw=0.8, dash=[1 * 0.8 * PT, 1.5 * 0.8 * PT])
    L.item("Limite do ABC Paulista", "linha", fc="#444444", lw=1.1); L.item("Limites municipais", "linha", fc="#8A847C", lw=0.6); legenda_base(L)
    L.nota(f"{TOT_OBITOS} óbitos com coordenada no período.\n2026: janeiro a setembro.", 0.05)
lay4, mz4 = par("Mapa 4. Óbitos de motociclistas e Faixa Azul", "Óbitos de motociclistas e vias com Faixa Azul, capital e ABC Paulista, 2022 a 2026", "mapa04",
                m4_ov, m4_zm, "Ampliação: centro expandido", 5000, m4_leg, 5,
                "Infosiga SP, microdados de sinistros e pessoas (out. 2026); CET-SP, histórico de implantações; IBGE (2022); GeoSEADE.", "mapa_4_obitos_hexagonos", "m4")
x, y = mapa_para_layout(ZM_POS, EXT["mapa04"]["ampliacao"], MZ_XY[0] - 7800, MZ_XY[1] + 7700)
lb = rotulo_layout(lay4, "setor central (16 km)", x, y, 30, 2.4, 4.8, va=Qt.AlignTop); lb.setZValue(6)

# ---------------------------------------------------------------- Mapa 5: densidade de kernel
K4 = ["#FDE7A6", "#F7A54A", "#D9532B", "#7A1F0C"]
def kernel_layer(gr):
    r = QgsRasterLayer(os.path.join(CAM, "kernel_obitos_moto_2022_2026.tif"), "Densidade de óbitos (kernel, raio de 1 km)"); assert r.isValid()
    P.addMapLayer(r, False); gr.addLayer(r)
    sh = QgsRasterShader(); fn = QgsColorRampShader(); fn.setColorRampType(QgsColorRampShader.Discrete)
    rot = ["0,15 a 0,5", "0,5 a 1,5", "1,5 a 3", "mais de 3"]
    fn.setColorRampItemList([QgsColorRampShader.ColorRampItem(QUEBRAS[i + 1] if i < 3 else float("inf"), QColor(K4[i]), rot[i]) for i in range(4)])
    fn.setClip(False); fn.setMinimumValue(QUEBRAS[0]); fn.setMaximumValue(100.0)
    sh.setRasterShaderFunction(fn); sh.setMinimumValue(QUEBRAS[0]); sh.setMaximumValue(100.0)
    rd = QgsSingleBandPseudoColorRenderer(r.dataProvider(), 1, sh); rd.setClassificationMin(QUEBRAS[0]); rd.setClassificationMax(100.0)
    r.setRenderer(rd); r.renderer().setOpacity(0.9)
    tr = QgsRasterTransparency(); px = QgsRasterTransparency.TransparentSingleValuePixel(); px.min = -1; px.max = QUEBRAS[0]; px.percentTransparent = 100
    tr.setTransparentSingleValuePixelList([px]); r.renderer().setRasterTransparency(tr)
    return r
def criticos(gr, det):
    return camada("hexagonos_obitos_1km", "Hexágonos com cinco ou mais óbitos", gr, lambda v: (categorias(v, "com_fa", [
        (1, QgsFillSymbol([QgsSimpleLineSymbolLayer(QColor("#2F6DB5"), (0.9 if det else 0.4) * PT)]), "Com Faixa Azul a até 100 m"),
        (0, QgsFillSymbol([QgsSimpleLineSymbolLayer(QColor("#111111"), (1.1 if det else 0.5) * PT)]), "Sem Faixa Azul a até 100 m")]), v.setSubsetString("\"critico\" = 1")))
def m5_ov(gr):
    rr = rot_mun(gr, 4.0, "#333333", FILTRO_AREA, "Rótulos")
    R = ref_layers(gr, area=True, limites=True, fino=True)
    return [rr, criticos(gr, False), fa_layer(gr, 0.5 ** 0.5)] + ordem_ref(R)[:5] + [kernel_layer(gr)] + ordem_ref(R)[5:]
def m5_zm(gr):
    rr = rot_mun(gr, 5.0, "#333333", FILTRO_AREA, "Rótulos", visivel=True)
    R = ref_layers(gr, area=True, limites=True)
    return [rr, criticos(gr, True), fa_layer(gr, 1.4 ** 0.5)] + ordem_ref(R)[:5] + [kernel_layer(gr)] + ordem_ref(R)[5:]
def m5_leg(L):
    L.grupo("Densidade de óbitos de motociclistas por km²\n(kernel quártico, raio de 1 km)")
    for c, r in zip(K4, ["0,15 a 0,5", "0,5 a 1,5", "1,5 a 3", "mais de 3"]): L.item(r, fc=c)
    L.espaco(); L.grupo("Hexágonos de 1 km com cinco ou mais óbitos")
    L.item("Com Faixa Azul a até 100 m", fc="none", ec="#2F6DB5", lw=0.9); L.item("Sem Faixa Azul a até 100 m", fc="none", ec="#111111", lw=1.1)
    L.espaco(); L.grupo("Referências"); L.item("Logradouros com Faixa Azul", "linha", fc=NAVY, lw=1.6)
    L.item("Limite do ABC Paulista", "linha", fc="#444444", lw=1.1); legenda_base(L, ferro=False)
    L.nota("Densidade acumulada no período, em células\nde 100 m. 2026: janeiro a setembro.", 0.05)
par("Mapa 5. Densidade de óbitos e áreas críticas", "Densidade de óbitos de motociclistas e áreas críticas sem Faixa Azul, capital e ABC Paulista, 2022 a 2026", "mapa05",
    m5_ov, m5_zm, "Ampliação: maior concentração de áreas críticas sem Faixa Azul", 5000, m5_leg, 5,
    "Infosiga SP, microdados de sinistros e pessoas (out. 2026); CET-SP, histórico de implantações; IBGE (2022); GeoSEADE.", "mapa_5_kernel_areas_criticas", "m5")

# ---------------------------------------------------------------- Mapa 6: favelas
def fav(gr): return camada("favelas_comunidades_2022", "Favelas e comunidades urbanas (2022)", gr, lambda v: simples(v, fill(ROXO, ROXO, 0.15, 0.75)))
def m6_ov(gr):
    rr = rot_mun(gr, 4.0, "#333333", FILTRO_AREA, "Rótulos")
    R = ref_layers(gr, area=True, limites=True, fino=True)
    return [rr, fa_layer(gr, 0.5 ** 0.5), R["abc"], R["lim"], pontos("obitos_moto_2022_2026", "Óbitos (2022 a 2026)", gr, "#E8622A", 0.6, 0.9), R["fer"], R["rf"], R["re"], fav(gr), R["ar"], R["rm"], R["ent"]]
def m6_zm(gr):
    rr = rot_mun(gr, 5.0, "#333333", FILTRO_AREA, "Rótulos", visivel=True)
    R = ref_layers(gr, area=True, limites=True)
    ob = pontos("obitos_moto_2022_2026", "Óbitos de motociclistas (2022 a 2026)", gr, "#E8622A", 2.0, 0.9, contorno="white")
    return [rr, fa_layer(gr, 1.4 ** 0.5), R["abc"], R["lim"], ob, R["fer"], R["rf"], R["re"], fav(gr), R["ar"], R["rm"], R["ent"]]
def m6_leg(L):
    L.grupo("Territórios"); L.item("Favelas e comunidades urbanas (2022)", fc=ROXO, ec=ROXO, lw=0.3)
    L.espaco(); L.grupo("Sinistralidade e intervenção"); L.item("Óbito de motociclista (2022 a 2026)", "ponto", fc="#E8622A", ms=2.6)
    L.item("Logradouros com Faixa Azul (traçado\npelos sinistros georreferenciados)", "linha", fc=NAVY, lw=1.6)
    leg_refs(L); L.nota("2026: janeiro a setembro.", 0.05)
par("Mapa 6. Favelas, óbitos e Faixa Azul", "Favelas e comunidades urbanas, óbitos de motociclistas e Faixa Azul, capital e ABC Paulista", "mapa06",
    m6_ov, m6_zm, "Ampliação: maior concentração de óbitos junto a favelas", 2000, m6_leg, 2,
    "IBGE, Censo Demográfico 2022, favelas e comunidades urbanas (2024); Infosiga SP (out. 2026); CET-SP; IBGE (2022); GeoSEADE.", "mapa_6_favelas", "m6")

# ---------------------------------------------------------------- mapas metropolitanos com ampliação do ABC
def coropletico(nome, titulo, chave, campo, txt, cores, rots, grupo_leg, fontes, media, arquivo, pref):
    lay, leg, esc, cred = pagina(nome, titulo); e = EXT[chave]
    g = root.addGroup(nome)
    rr = rot_mun(g, 4.6, "#222222", "\"grupo\" <> 'ABC'", "Rótulos: valores", campo=f'"{txt}"')
    R = ref_layers(g, abc_cor=NAVY, abc_lw=1.6)
    t = camada("municipios_rmsp", grupo_leg.replace("\n", " "), g, lambda v: categorias(v, campo, [(i, fill(c, "white", 0.8), r) for i, (c, r) in enumerate(zip(cores, rots))]))
    ordem = [rr, R["abc"], R["fer"], R["rf"], R["re"], t, R["rm"], R["ent"]]
    gi = g.addGroup("Ampliação: ABC Paulista")
    ri = rot_mun(gi, 4.0, "#222222", "\"grupo\" = 'ABC'", "Rótulos: ABC", campo=f'"NM_MUN" || \'\\n\' || "{txt}"')
    Ri = ref_layers(gi, abc_cor=NAVY, abc_lw=1.6)
    ti = camada("municipios_rmsp", grupo_leg.replace("\n", " ") + " (ampliação)", gi, lambda v: categorias(v, campo, [(i, fill(c, "white", 0.8), r) for i, (c, r) in enumerate(zip(cores, rots))]))
    ordem_i = [ri, Ri["abc"], Ri["fer"], Ri["rf"], Ri["re"], ti, Ri["ent"]]
    mp = quadro(lay, MAP_POS, e["principal"], ordem, "mapa", 20000)
    mi = quadro(lay, IN_POS, e["embutido"], ordem_i, "ampliação", None, moldura_pt=0.9, z=10)
    ampliacao(lay, mp, MAP_POS, e["principal"], mi, IN_POS, e["embutido"], modo="abaixo")
    rotulo_de_quadro(lay, IN_POS, "Ampliação: ABC Paulista", embaixo=True, z=11)
    L = Legenda(leg); L.grupo(grupo_leg)
    for c, r in zip(cores, rots): L.item(r, fc=c, ec="#bbbbbb", lw=0.3)
    if media: L.espaco(0.005); L.nota(media, L.y, 5.4, base=False); L.espaco(0.04)
    L.espaco(); L.grupo("Referências"); L.item("Limite do ABC Paulista", "linha", fc=NAVY, lw=1.4); legenda_base(L)
    L.nota("Valores rotulados no centro de cada município.", 0.06)
    norte_escala(esc, mp, e["principal"], 20); creditos(cred, fontes)
    registrar(lay, arquivo, ordem + ordem_i, pref)

LAR = ["#FEF0E1", "#FDCB97", "#FB9B4F", "#E8622A", "#A63C14"]
coropletico("Mapa 8. Óbitos de motociclistas por frota", "Óbitos de motociclistas por frota de motocicletas, municípios da RMSP, 2022 a 2025", "mapa08",
            "cl_taxa", "txt_taxa", LAR, ["até 1,5", "1,5 a 2,5", "2,5 a 3,5", "3,5 a 4,5", "mais de 4,5"], "Óbitos de motociclistas por ano,\npor 10 mil motocicletas",
            "Infosiga SP, microdados (out. 2026); DETRAN-SP, frota ativa (out. 2026); IBGE (2022); GeoSEADE.", f"RMSP: {TAXA_RMSP}", "mapa_8_taxa_obitos_frota", "m8")
coropletico("Mapa 7. Atividade remunerada entre habilitados", "Atividade remunerada entre os habilitados para motocicleta, municípios da RMSP, outubro de 2026", "mapa07",
            "cl_ear", "txt_ear", LAR, ["até 34%", "34 a 38%", "38 a 42%", "42 a 46%", "mais de 46%"], "Habilitados na categoria A com\natividade remunerada declarada",
            "DETRAN-SP, condutores habilitados ativos (out. 2026); IBGE (2022); GeoSEADE.", "Média estadual: 34,3%", "mapa_7_ear_habilitados", "m7")
coropletico("Extra. Motocicletas na frota ativa", "Participação de motocicletas na frota ativa, municípios da RMSP, outubro de 2026", "extra_frota",
            "cl_frota", "txt_frota", LAR, ["até 12%", "12 a 15%", "15 a 18%", "18 a 21%", "mais de 21%"], "Motocicletas na frota ativa",
            "DETRAN-SP, frota ativa (out. 2026); IBGE (2022); GeoSEADE.", "Média estadual: 21,6%", "extra_motocicletas_na_frota", "extra_frota")
coropletico("Extra. Rendimento do responsável", "Rendimento médio mensal do responsável pelo domicílio, municípios da RMSP, Censo 2022", "extra_renda",
            "cl_renda", "txt_renda", ["#E8F0F7", "#BCD2E6", "#86AECF", "#4F80AE", "#1F4E79"],
            ["até R$ 2.500", "R$ 2.500 a 3.000", "R$ 3.000 a 3.500", "R$ 3.500 a 4.500", "mais de R$ 4.500"], "Rendimento médio do responsável",
            "IBGE, Censo Demográfico 2022, agregados por municípios, rendimento do responsável (2026); GeoSEADE.", None, "extra_rendimento_do_responsavel", "extra_renda")

# ---------------------------------------------------------------- temas, estilos, gravação e exportação
def exporta(lay, nome):
    ex = QgsLayoutExporter(lay)
    ps = QgsLayoutExporter.PdfExportSettings(); ps.dpi = 300; ps.rasterizeWholeImage = False
    ex.exportToPdf(os.path.join(EXP, nome + ".pdf"), ps)
    im = QgsLayoutExporter.ImageExportSettings(); im.dpi = 300; im.generateWorldFile = False; im.exportMetadata = False
    ex.exportToImage(os.path.join(EXP, nome + ".png"), im)

mtc = P.mapThemeCollection()
for lay, arq, camadas, pref in FEITOS:
    rec = QgsMapThemeCollection.MapThemeRecord()
    for v in camadas: rec.addLayerRecord(QgsMapThemeCollection.MapThemeLayerRecord(v))
    mtc.insert(lay.name(), rec)
    for v in camadas:
        if isinstance(v, QgsVectorLayer): salva_estilo(v, pref)
        else: v.saveNamedStyle(os.path.join(EST, f"{pref}__kernel.qml"))
for no in root.children(): no.setExpanded(False)
for no in root.children()[1:]: no.setItemVisibilityChecked(False)
P.write(os.path.join(Q, "dissertacao_faixa_azul_mapas.qgz"))
for lay, arq, _, _ in FEITOS:
    exporta(lay, arq); print("exportado:", arq)
print("projeto:", os.path.join(Q, "dissertacao_faixa_azul_mapas.qgz"))
