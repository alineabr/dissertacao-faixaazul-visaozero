"""05_tipologia.py: extrai do instrumento de pesquisa a tipologia de aderência (aba 18) e a codificação
da camada midiática (aba 27), recalcula as posições pela regra da aba 18 e grava as proporções das Figuras 9 e 10."""
import glob, os
import openpyxl, pandas as pd
from config import RAIZ, PROC
arq = sorted(glob.glob(os.path.join(RAIZ, "instrumento", "planilha_faixaazul_INSTRUMENTO-UNICO_v*.xlsx")))[-1]
wb = openpyxl.load_workbook(arq)
ws = wb["18_Tipologia de Aderência"]
cols = [c.value for c in ws[3]]
df = pd.DataFrame([r for r in ws.iter_rows(min_row=4, values_only=True)], columns=cols)
df = df[df["ID Doc"].astype(str).str.match(r"^[IAM]-\d+")]
def pos(D, O):
    if D == "NA" or O == "NA": return "Não aplicável"
    if O == -1: return "Invertido"
    if D >= 1 and O >= 1: return "Acoplado"
    if D >= 1 and O == 0: return "Cerimonial"
    if D == 0 and O >= 1: return "Tácito"
    return "Ausente"
df["posicao"] = [pos(d, o) for d, o in zip(df["Declaração (D)"], df["Operação (O)"])]
df["principio"] = df["Princípio"].str.split(".").str[0]
df[["ID Doc", "Documento", "Camada", "Esfera", "Data", "principio", "Declaração (D)", "Operação (O)", "posicao"]].to_csv(
    os.path.join(PROC, "tipologia_aderencia.csv"), sep=";", index=False)
ws = wb["27_Codificação Midiática"]
cols = [c.value for c in ws[3]]
m = pd.DataFrame([r for r in ws.iter_rows(min_row=4, values_only=True) if r[0] and str(r[0]).startswith("M-")], columns=cols)
m.to_csv(os.path.join(PROC, "codificacao_midiatica.csv"), sep=";", index=False)
def prop(posicoes, grupo):
    v = posicoes.value_counts(); n = int(len(posicoes) - v.get("Não aplicável", 0))
    ap = v.get("Acoplado", 0) + v.get("Tácito", 0) + v.get("Alinhado", 0)
    return dict(grupo=grupo, n=n, aproximacao=100 * ap / n, cerimonial=100 * v.get("Cerimonial", 0) / n,
                ausente=100 * v.get("Ausente", 0) / n, invertido=100 * v.get("Invertido", 0) / n)
g = [prop(df[df.Esfera == "Executivo municipal (SP)"].posicao, "Executivo municipal (SP)"),
     prop(df[df.Esfera == "Executivo federal"].posicao, "Executivo federal"),
     prop(df[df.Esfera.str.startswith("Legislativo")].posicao, "Legislativo municipal (BH)"),
     prop(df[df.Camada == "Acadêmico"].posicao, "Avaliações acadêmicas"),
     prop(m[["P1", "P2", "P4", "P5", "P8", "P9b"]].stack(), "Imprensa")]
g = pd.DataFrame(g); g.round(1).to_csv(os.path.join(PROC, "tipologia_proporcoes.csv"), sep=";", index=False)
print(g.round(1).to_string(index=False))
seis = df[df["ID Doc"].isin(["I-012", "I-023", "I-024", "I-027", "I-021", "I-020"])]
print("seis documentos institucionais:", seis.posicao.value_counts().to_dict(), "total", len(seis))
