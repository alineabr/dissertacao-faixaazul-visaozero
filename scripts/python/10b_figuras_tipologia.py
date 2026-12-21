# Executado ao final de 10_figuras.py (usa plt, pd, np, br, salva, W, H e a paleta já definidos).
# Figura 9: posição de cada documento frente aos treze princípios; Figura 10: proporções por esfera e camada.
from matplotlib.patches import Rectangle
tip = pd.read_csv(os.path.join(PROC, "tipologia_aderencia.csv"), sep=";")
ordem = ["I-012", "I-023", "I-024", "I-027", "I-021", "A-024", "A-001", "I-020", "I-056", "I-057"]
rot = {"I-012": "Proposta à SENATRAN (dez/2021)", "I-023": "Campanha educativa (dez/2021)",
       "I-024": "Peça Sou Faixa Azul (dez/2022)", "I-027": "Página institucional da CET",
       "I-021": "Portaria SENATRAN 217 (2025)", "A-024": "Costa et al., Insper (2025)",
       "A-001": "Humberto et al., consórcio (2026)", "I-020": "2º Relatório Consolidado (2026)",
       "I-056": "Portaria SENATRAN 292 (2026)", "I-057": "Nota Técnica CMBH (2026)"}
princ = ["P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8", "P9a", "P9b", "P10", "P11", "P12"]
cor = {"Acoplado": (NAVY, "A", "white"), "Tácito": (CLARO, "T", "#1F1F1F"), "Cerimonial": ("#CDB6E0", "C", "#1F1F1F"),
       "Invertido": (ROXO, "I", "white"), "Ausente": ("#E4E4E4", "", "#1F1F1F"), "Não aplicável": ("white", "n.a.", CINZA)}
fig, ax = plt.subplots(figsize=(W, 5.0)); ax.grid(False)
for i, d in enumerate(ordem):
    sub = tip[tip["ID Doc"] == d].set_index("principio").posicao
    for j, p in enumerate(princ):
        fc, txt, tc = cor[sub.get(p, "Não aplicável")]
        ax.add_patch(Rectangle((j, i), 0.94, 0.88, fc=fc, ec="#BDBDBD" if fc == "white" else "none", lw=0.6))
        ax.text(j + 0.47, i + 0.44, txt, ha="center", va="center", fontsize=8.6 if txt != "n.a." else 7, color=tc,
                fontweight="bold" if txt in ("A", "I") else "normal")
ax.set_xlim(-0.05, len(princ)); ax.set_ylim(len(ordem), -0.12)
ax.set_xticks(np.arange(len(princ)) + 0.47, princ, fontsize=9); ax.xaxis.tick_top()
ax.set_yticks(np.arange(len(ordem)) + 0.44, [rot[d] for d in ordem], fontsize=9)
for lab, d in zip(ax.get_yticklabels(), ordem):
    if d.startswith("A-"): lab.set_style("italic")
for sp in ax.spines.values(): sp.set_visible(False)
ax.tick_params(length=0)
from matplotlib.patches import Patch
ax.legend(handles=[Patch(fc=cor[k][0], ec="#BDBDBD" if k == "Não aplicável" else "none", label=f"{cor[k][1] or '—'.replace('—', 'célula cinza')}: {k.lower()}" if k != "Ausente" else "cinza: ausente")
                   for k in ["Acoplado", "Tácito", "Cerimonial", "Invertido", "Ausente", "Não aplicável"]],
          loc="upper center", bbox_to_anchor=(0.42, -0.02), ncol=6, fontsize=8, handlelength=1.2, columnspacing=1.0)
salva(fig, "figura09_tipologia_aderencia.png")

pr = pd.read_csv(os.path.join(PROC, "tipologia_proporcoes.csv"), sep=";")
pr = pr.iloc[::-1].reset_index(drop=True)
fig, ax = plt.subplots(figsize=(W, H)); ax.grid(axis="x"); ax.grid(axis="y", visible=False)
cats = [("aproximacao", NAVY, "aproximação (acoplado e tácito)", "white"), ("cerimonial", "#CDB6E0", "cerimonial", "#1F1F1F"),
        ("ausente", "#D9D9D9", "ausente", "#1F1F1F"), ("invertido", ROXO, "invertido", "white")]
left = np.zeros(len(pr))
for c, fc, lab, tc in cats:
    ax.barh(range(len(pr)), pr[c], left=left, color=fc, height=0.62, label=lab)
    for k, (l, v) in enumerate(zip(left, pr[c])):
        if v >= 6: ax.text(l + v / 2, k, f"{v:.0f}%", ha="center", va="center", fontsize=8.8, color=tc)
    left += pr[c].values
ax.set_yticks(range(len(pr)), [f"{g} (n = {n})" for g, n in zip(pr.grupo, pr.n)], fontsize=9.3)
ax.set_xlim(0, 100); ax.set_xlabel("% dos julgamentos aplicáveis"); ax.tick_params(axis="y", length=0)
ax.legend(loc="upper center", bbox_to_anchor=(0.45, 1.13), ncol=4, fontsize=8.8)
salva(fig, "figura10_proporcoes_esfera_camada.png")
