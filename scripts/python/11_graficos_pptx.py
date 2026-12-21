"""11_graficos_pptx.py: apresentação com todos os gráficos da dissertação como gráficos nativos do PowerPoint
(editáveis: clique com o botão direito > Editar dados). Figura 2 (esquema) e mapas entram como imagem."""
import os
import pandas as pd, numpy as np
from pptx import Presentation
from pptx.util import Cm, Pt
from pptx.chart.data import CategoryChartData, XyChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_LABEL_POSITION
from pptx.dml.color import RGBColor
from config import RAIZ, RAW, PROC, FIG, NAVY, ROXO, CLARO, CINZA
C = lambda h: RGBColor.from_string(h.lstrip("#"))
OUT = os.path.join(RAIZ, "outputs", "dissertacao_faixa_azul_graficos_editaveis.pptx")
prs = Presentation(); prs.slide_width, prs.slide_height = Cm(33.867), Cm(19.05)
BL = prs.slide_layouts[6]

def slide(titulo, nota):
    s = prs.slides.add_slide(BL)
    tb = s.shapes.add_textbox(Cm(1.2), Cm(0.6), Cm(31.5), Cm(2.2)); tf = tb.text_frame; tf.word_wrap = True
    p = tf.paragraphs[0]; p.text = titulo; p.font.size = Pt(18); p.font.bold = True; p.font.color.rgb = C("#222222")
    nb = s.shapes.add_textbox(Cm(1.2), Cm(17.2), Cm(31.5), Cm(1.6)); nf = nb.text_frame; nf.word_wrap = True
    q = nf.paragraphs[0]; q.text = nota; q.font.size = Pt(10); q.font.color.rgb = C(CINZA)
    return s

def estilo(ch, cores, legenda=True, fmt=None, rotulos=False):
    ch.font.size = Pt(11); ch.font.name = "Arial"
    ch.has_legend = legenda and len(ch.plots[0].series) > 1 or (legenda and len(ch.plots) > 1)
    if ch.has_legend: ch.legend.position = XL_LEGEND_POSITION.TOP; ch.legend.include_in_layout = False
    for plot in ch.plots:
        for s, c in zip(plot.series, cores):
            f = s.format
            try:
                f.fill.solid(); f.fill.fore_color.rgb = C(c)
            except Exception: pass
            f.line.color.rgb = C(c)
            if hasattr(s, "smooth"): s.smooth = False
        if rotulos:
            plot.has_data_labels = True; dl = plot.data_labels; dl.font.size = Pt(9)
            if fmt: dl.number_format = fmt; dl.number_format_is_linked = False
    return ch

def add(s, tipo, dados, x=Cm(1.2), y=Cm(3.0), w=Cm(31.5), h=Cm(14)):
    return s.shapes.add_chart(tipo, x, y, w, h, dados).chart

ser = pd.read_csv(os.path.join(PROC, "infosiga_series_anuais.csv"), sep=";"); ser = ser[ser.ano >= 2015]
S = ser.set_index("ano")
sim = pd.read_csv(os.path.join(PROC, "sim_series_anuais.csv"), sep=";").set_index("ano")
bm = pd.read_csv(os.path.join(PROC, "sim_brasil_motociclistas_anual.csv"), sep=";").set_index("ano").obitos_V20_V39
abc = pd.read_csv(os.path.join(PROC, "abc_base_analitica.csv"), sep=";")
FONTE_INF = "Fonte: elaborada pela autora a partir dos microdados abertos do Infosiga SP (extração de outubro de 2026)."

# capa
s = prs.slides.add_slide(BL)
tb = s.shapes.add_textbox(Cm(2), Cm(6), Cm(30), Cm(6)).text_frame; tb.word_wrap = True
tb.paragraphs[0].text = "A Faixa Azul como controvérsia tecnopolítica"; tb.paragraphs[0].font.size = Pt(30); tb.paragraphs[0].font.bold = True
p = tb.add_paragraph(); p.text = "Gráficos editáveis da dissertação (Figuras 1 a 15) e mapas. Cada gráfico é nativo do PowerPoint: clique com o botão direito e escolha Editar dados."; p.font.size = Pt(16)

# Figura 1
it = [("Capital, óbitos de motociclistas", S.capital_moto[2025] / S.capital_moto[2015] - 1),
      ("Capital, óbitos no trânsito", S.capital_obitos[2025] / S.capital_obitos[2015] - 1),
      ("Estado de SP, óbitos de motociclistas", S.estado_moto[2025] / S.estado_moto[2015] - 1),
      ("Estado de SP, óbitos no trânsito", S.estado_obitos[2025] / S.estado_obitos[2015] - 1),
      ("Brasil, óbitos de motociclistas (SIM)", bm[2025] / bm[2015] - 1)]
d = CategoryChartData(); d.categories = [a for a, _ in it]; d.add_series("variação 2015-2025 (%)", [round(100 * v, 1) for _, v in it])
s = slide("Figura 1. Variação dos óbitos no trânsito e dos óbitos de motociclistas, Brasil, Estado e Município de São Paulo, 2015 a 2025",
          "Brasil: SIM, grupos V20-V39, por residência. São Paulo: Infosiga SP. " + FONTE_INF)
ch = estilo(add(s, XL_CHART_TYPE.BAR_CLUSTERED, d), [NAVY], rotulos=True, fmt='0.0')
pts = ch.plots[0].series[0].points
for k, (lab, _) in enumerate(it):
    pts[k].format.fill.solid(); pts[k].format.fill.fore_color.rgb = C(CINZA if "trânsito" in lab else NAVY)

# Figura 2 (esquema) como imagem
s = slide("Figura 2. Esquema da estrutura setorial da metrópole paulistana e da posição do ABC Paulista",
          "Esquema interpretativo, sem escala (imagem; versão vetorial em outputs/figuras/vetor). Fonte: elaborada pela autora.")
s.shapes.add_picture(os.path.join(FIG, "figura02_estrutura_setorial.png"), Cm(7), Cm(3.0), height=Cm(14))

# Figura 3
ev = pd.read_csv(os.path.join(RAW, "cet", "cet_historico_implantacoes_km.csv"), sep=";")
ev["acum"] = ev.km.cumsum().round(1)
d = CategoryChartData(); d.categories = list(ev.data); d.add_series("extensão acumulada (km)", list(ev.acum))
s = slide("Figura 3. Extensão acumulada da Faixa Azul na cidade de São Paulo, 2022 a 2026",
          "Marcos: Portaria 217/2025 (13/03/2025); 2º Relatório Consolidado (abr/2026); SENATRAN sem ato decisório (21/09/2026). Fonte: histórico de implantações da CET-SP.")
estilo(add(s, XL_CHART_TYPE.LINE_MARKERS, d), [NAVY], legenda=False)

# Figura 4
cor = pd.read_csv(os.path.join(PROC, "infosiga_corredores_abc.csv"), sep=";").pivot(index="ano", columns="corredor", values="sinistros_com_moto")
d = CategoryChartData(); d.categories = [str(a) for a in cor.index]
for c in cor.columns: d.add_series(c, list(cor[c]))
s = slide("Figura 4. Sinistros com envolvimento de motocicleta nos corredores de Faixa Azul do ABC Paulista, 2019 a 2026",
          "Todas as grafias do logradouro no município; 2026 de janeiro a setembro. " + FONTE_INF)
estilo(add(s, XL_CHART_TYPE.LINE_MARKERS, d), [NAVY, ROXO], rotulos=True, fmt='0')

# Figura 5 (a) e (b)
s = slide("Figura 5. Óbitos no trânsito no município de São Paulo segundo duas bases oficiais: (a) todos os modos, 2015 a 2025; (b) motociclistas, 2015 a 2025",
          "SIM por local de ocorrência: V01-V89 em (a) e V20-V39 em (b). Fonte: SIM/TabNet e Infosiga SP.")
d = CategoryChartData(); a = list(range(2015, 2026)); d.categories = [str(x) for x in a]
d.add_series("Infosiga SP", [int(S.capital_obitos[x]) for x in a]); d.add_series("SIM, por local de ocorrência", [int(sim.capital_total_oco[x]) for x in a])
estilo(add(s, XL_CHART_TYPE.LINE_MARKERS, d, w=Cm(17.5)), [NAVY, ROXO])
d = CategoryChartData(); a = list(range(2015, 2026)); d.categories = [str(x) for x in a]
d.add_series("Infosiga SP", [int(S.capital_moto[x]) for x in a]); d.add_series("SIM, por local de ocorrência", [int(sim.capital_moto_oco[x]) for x in a])
estilo(add(s, XL_CHART_TYPE.LINE_MARKERS, d, x=Cm(19.2), w=Cm(13.5)), [NAVY, ROXO])

# Figura 6
d = CategoryChartData(); d.categories = [str(x) for x in S.index]
d.add_series("Estado de São Paulo", list((100 * S.estado_moto / S.estado_obitos).round(1)))
d.add_series("Município de São Paulo", list((100 * S.capital_moto / S.capital_obitos).round(1)))
s = slide("Figura 6. Participação dos motociclistas no total de óbitos no trânsito, Estado e Município de São Paulo, 2015 a 2026 (%)",
          "2026 de janeiro a setembro. " + FONTE_INF)
estilo(add(s, XL_CHART_TYPE.LINE_MARKERS, d), [NAVY, ROXO], rotulos=True, fmt='0.0')

# Figura 7
t = S.loc[2019:]
s = slide("Figura 7. Vítimas e letalidade dos sinistros com motocicleta, Estado de São Paulo, 2019 a 2026",
          "Letalidade = óbitos / vítimas de motocicleta; 2026 de janeiro a setembro. " + FONTE_INF)
d = CategoryChartData(); d.categories = [str(x) for x in t.index]; d.add_series("vítimas de motocicleta", list(t.estado_vitimas_moto))
estilo(add(s, XL_CHART_TYPE.COLUMN_CLUSTERED, d, w=Cm(17.5)), [CLARO], legenda=False, rotulos=True, fmt='#,##0')
d = CategoryChartData(); d.categories = [str(x) for x in t.index]; d.add_series("letalidade (%)", list((100 * t.estado_moto / t.estado_vitimas_moto).round(2)))
estilo(add(s, XL_CHART_TYPE.LINE_MARKERS, d, x=Cm(19.2), w=Cm(13.5)), [ROXO], legenda=False, rotulos=True, fmt='0.00')

# Figura 8
tr = pd.read_csv(os.path.join(PROC, "infosiga_turno_moto.csv"), sep=";").set_index("turno").loc[["MANHA", "TARDE", "NOITE", "MADRUGADA"]]
cats = ["Manhã", "Tarde", "Noite", "Madrugada"]
s = slide("Figura 8. Distribuição de vítimas, de óbitos e letalidade dos sinistros com motocicleta por turno, Estado de São Paulo, 2019 a 2026",
          "Registros sem turno informado excluídos. " + FONTE_INF)
d = CategoryChartData(); d.categories = cats
d.add_series("% das vítimas", list((100 * tr.vitimas / tr.vitimas.sum()).round(1))); d.add_series("% dos óbitos", list((100 * tr.obitos / tr.obitos.sum()).round(1)))
estilo(add(s, XL_CHART_TYPE.COLUMN_CLUSTERED, d, w=Cm(17.5)), [CLARO, NAVY], rotulos=True, fmt='0.0')
d = CategoryChartData(); d.categories = cats; d.add_series("letalidade (%)", list((100 * tr.obitos / tr.vitimas).round(2)))
estilo(add(s, XL_CHART_TYPE.LINE_MARKERS, d, x=Cm(19.2), w=Cm(13.5)), [ROXO], legenda=False, rotulos=True, fmt='0.00')

# Figura 9 (tabela nativa colorida)
tip = pd.read_csv(os.path.join(PROC, "tipologia_aderencia.csv"), sep=";")
ordem = ["I-012", "I-023", "I-024", "I-027", "I-021", "A-024", "A-001", "I-020", "I-056", "I-057"]
rot = {"I-012": "Proposta à SENATRAN (dez/2021)", "I-023": "Campanha educativa (dez/2021)", "I-024": "Peça Sou Faixa Azul (dez/2022)",
       "I-027": "Página institucional da CET", "I-021": "Portaria SENATRAN 217 (2025)", "A-024": "Costa et al., Insper (2025)",
       "A-001": "Humberto et al., consórcio (2026)", "I-020": "2º Relatório Consolidado (2026)", "I-056": "Portaria SENATRAN 292 (2026)",
       "I-057": "Nota Técnica CMBH (2026)"}
princ = ["P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8", "P9a", "P9b", "P10", "P11", "P12"]
cor9 = {"Acoplado": (NAVY, "A", "FFFFFF"), "Tácito": (CLARO, "T", "1F1F1F"), "Cerimonial": ("#CDB6E0", "C", "1F1F1F"),
        "Invertido": (ROXO, "I", "FFFFFF"), "Ausente": ("#E4E4E4", "", "1F1F1F"), "Não aplicável": ("#FFFFFF", "n.a.", "5F5F5F")}
s = slide("Figura 9. Posição dos documentos frente aos treze princípios da Visão Zero e do Sistema Seguro",
          "A acoplado; T tácito; C cerimonial; I invertido; cinza ausente; n.a. não aplicável. Fonte: instrumento de pesquisa, aba 18.")
tbl = s.shapes.add_table(len(ordem) + 1, len(princ) + 1, Cm(1.2), Cm(3.0), Cm(31.5), Cm(13.5)).table
tbl.columns[0].width = Cm(8.5)
for j in range(1, len(princ) + 1): tbl.columns[j].width = Cm(23.0 / len(princ))
tbl.cell(0, 0).text = "Documento"
for j, p_ in enumerate(princ, 1): tbl.cell(0, j).text = p_
for i, dd in enumerate(ordem, 1):
    tbl.cell(i, 0).text = rot[dd]
    sub = tip[tip["ID Doc"] == dd].set_index("principio").posicao
    for j, p_ in enumerate(princ, 1):
        fc, tx, tc = cor9[sub.get(p_, "Não aplicável")]
        c = tbl.cell(i, j); c.text = tx; c.fill.solid(); c.fill.fore_color.rgb = C(fc)
        r = c.text_frame.paragraphs[0]; r.font.size = Pt(11); r.font.color.rgb = RGBColor.from_string(tc); r.font.bold = tx in ("A", "I")
for row in tbl.rows:
    for c in row.cells:
        for p_ in c.text_frame.paragraphs:
            if p_.font.size is None: p_.font.size = Pt(11)

# Figura 10
pr = pd.read_csv(os.path.join(PROC, "tipologia_proporcoes.csv"), sep=";")
d = CategoryChartData(); d.categories = [f"{g} (n = {n})" for g, n in zip(pr.grupo, pr.n)]
for c, lab in [("aproximacao", "aproximação"), ("cerimonial", "cerimonial"), ("ausente", "ausente"), ("invertido", "invertido")]:
    d.add_series(lab, list(pr[c].round(1)))
s = slide("Figura 10. Proporção de julgamentos de aproximação e de afastamento do paradigma, por esfera e camada (%)",
          "Aproximação reúne acoplado e tácito e, na imprensa, o enquadramento alinhado. Fonte: instrumento de pesquisa, abas 18 e 27.")
estilo(add(s, XL_CHART_TYPE.BAR_STACKED_100, d), [NAVY, "#CDB6E0", "#D9D9D9", ROXO], rotulos=True, fmt='0')

# Figura 11
f = abc.sort_values("frota_pct")
d = CategoryChartData(); d.categories = list(f.nome); d.add_series("% de motocicletas na frota ativa", list(f.frota_pct.round(1)))
det = pd.read_csv(os.path.join(PROC, "detran_municipios_sp.csv"), sep=";")
s = slide("Figura 11. Participação de motocicletas na frota ativa por município do ABC Paulista, outubro de 2026 (%)",
          "Motociclo + motoneta. Média estadual: " + f"{100 * det.moto.sum() / det.total.sum():.1f}".replace(".", ",") + "%. Fonte: DETRAN-SP, frota ativa, out/2026.")
estilo(add(s, XL_CHART_TYPE.BAR_CLUSTERED, d), [NAVY], legenda=False, rotulos=True, fmt='0.0')

# Figuras 12 a 14 (dispersões)
def disp(n, titulo, x, y, nota):
    d = XyChartData()
    for nome, xi, yi in zip(abc.nome, abc[x], abc[y]):
        sr = d.add_series(nome); sr.add_data_point(float(xi), float(yi))
    s = slide(titulo, nota); ch = add(s, XL_CHART_TYPE.XY_SCATTER, d)
    ch.has_legend = True; ch.legend.position = XL_LEGEND_POSITION.RIGHT; ch.font.size = Pt(11)
    for sr in ch.plots[0].series:
        sr.marker.size = 11; sr.marker.format.fill.solid(); sr.marker.format.fill.fore_color.rgb = C(NAVY)
cr = pd.read_csv(os.path.join(PROC, "abc_correlacoes.csv"), sep=";").set_index("par")
fr = lambda k: f"Pearson {cr.pearson[k]:.2f}; Spearman {cr.spearman[k]:.2f}; n = 7".replace(".", ",")
disp(12, "Figura 12. Rendimento médio do responsável pelo domicílio (2022) e participação de motocicletas na frota ativa (out/2026), ABC Paulista",
     "renda22", "frota_pct", fr("renda 2022 x % motos") + ". Fonte: IBGE, Censo 2022; DETRAN-SP.")
disp(13, "Figura 13. Índice de Vulnerabilidade Social de 2010 e participação de motocicletas na frota ativa (out/2026), ABC Paulista",
     "ivs2010", "frota_pct", fr("IVS 2010 x % motos") + ". Fonte: Ipea, Atlas da Vulnerabilidade Social; DETRAN-SP.")
disp(14, "Figura 14. Rendimento médio do responsável (2022) e atividade remunerada entre os habilitados para motocicleta, ABC Paulista",
     "renda22", "pct_ear", fr("renda 2022 x % EAR") + ". Fonte: IBGE, Censo 2022; DETRAN-SP, condutores habilitados, out/2026.")

# Figura 15
sa = pd.read_csv(os.path.join(PROC, "sim_abc_municipios.csv"), sep=";")
o = sa[sa.serie == "moto_oco"].groupby("mun").obitos.sum(); r_ = sa[sa.serie == "moto_res"].groupby("mun").obitos.sum()
ordm = ["SANTO ANDRE", "SAO BERNARDO DO CAMPO", "SAO CAETANO DO SUL", "DIADEMA", "MAUA", "RIBEIRAO PIRES", "RIO GRANDE DA SERRA"]
nm = dict(zip(abc.mun, abc.nome))
d = CategoryChartData(); d.categories = [nm[k] for k in ordm]
d.add_series("por local de ocorrência", [int(o[k]) for k in ordm]); d.add_series("por local de residência", [int(r_[k]) for k in ordm])
s = slide("Figura 15. Óbitos de motociclistas por local de ocorrência e por local de residência, municípios do ABC Paulista, 2015 a 2025",
          "SIM, grupos V20-V39. Fonte: SIM/TabNet.")
estilo(add(s, XL_CHART_TYPE.COLUMN_CLUSTERED, d), [NAVY, ROXO], rotulos=True, fmt='0')

# mapas como imagem
MAPAS = os.path.join(RAIZ, "outputs", "mapas")
for arq, tit in [("mapa01_localizacao_abc.png", "Mapa 1. Localização do ABC Paulista na Região Metropolitana de São Paulo"),
                 ("mapa02_expansao_faixa_azul.png", "Mapa 2. Expansão da Faixa Azul por fase de implantação, capital e ABC, 2022 a 2025"),
                 ("mapa03_corredores_abc.png", "Mapa 3. Corredores com Faixa Azul no ABC: sinistros e óbitos de motociclistas, 2019 a 2026"),
                 ("mapa04_obitos_hexagonos.png", "Mapa 4. Óbitos de motociclistas e logradouros com Faixa Azul, capital e ABC, 2022 a 2026"),
                 ("mapa05_kernel_areas_criticas.png", "Mapa 5. Densidade de óbitos de motociclistas e áreas críticas sem Faixa Azul, 2022 a 2026"),
                 ("mapa06_favelas.png", "Mapa 6. Favelas e comunidades urbanas, óbitos de motociclistas e Faixa Azul"),
                 ("mapa07_ear_habilitados.png", "Mapa 7. Atividade remunerada entre os habilitados para motocicleta, RMSP"),
                 ("mapa08_taxa_obitos_frota.png", "Mapa 8. Óbitos de motociclistas por frota de motocicletas, RMSP, 2022 a 2025")]:
    pth = os.path.join(MAPAS, arq)
    if os.path.exists(pth):
        s = slide(tit, "Imagem. O mapa editável está no projeto QGIS (qgis/dissertacao_faixa_azul_mapas.qgz).")
        s.shapes.add_picture(pth, Cm(6.5), Cm(2.9), height=Cm(14.2))
prs.save(OUT); print("gravado", OUT, len(prs.slides), "slides")
