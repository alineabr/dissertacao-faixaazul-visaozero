"""02_sim.py: lê as extrações do TabNet/SIM depositadas em data/raw/sim e grava séries por ano.

Regras: descarta a linha 'Total' do corpo da tabela; '-' vale zero; o código de 6 dígitos do município
(IBGE sem dígito verificador) identifica a capital (355030) e os municípios do ABC.
"""
import glob, io, os, re
import pandas as pd
from config import RAW, PROC, ABC

def le_tabnet(caminho):
    txt = open(caminho, encoding="latin1").read().splitlines()
    ini = next(i for i, l in enumerate(txt) if l.startswith('"Munic'))
    linhas = [txt[ini]]
    for l in txt[ini + 1:]:
        if l.startswith('"Total') or not l.startswith('"'): break
        linhas.append(l)
    df = pd.read_csv(io.StringIO("\n".join(linhas)), sep=";", dtype=str)
    df = df.rename(columns={df.columns[0]: "rotulo"}).drop(columns=["Total"], errors="ignore")
    df["cod6"] = df.rotulo.str.extract(r"^\s*(\d{6})")
    df = df.melt(id_vars=["rotulo", "cod6"], var_name="ano", value_name="obitos")
    df["obitos"] = pd.to_numeric(df.obitos.replace("-", "0"), errors="coerce").fillna(0).astype(int)
    df["ano"] = df.ano.astype(int)
    return df

D = os.path.join(RAW, "sim")
arq = {
    "brasil_total": "tabnet_sim_brasil_V01-V89_residencia_municipios_2015-2026.csv",
    "sp_total_oco": "tabnet_sim_sp_V01-V89_ocorrencia_municipios_2015-2026.csv",
    "sp_total_res": "tabnet_sim_sp_V01-V89_residencia_municipios_2015-2026.csv",
    "sp_moto_oco": "tabnet_sim_sp_V20-V39_ocorrencia_municipios_2019-2025.csv",
    "sp_moto_res": "tabnet_sim_sp_V20-V39_residencia_municipios_2019-2025.csv",
}
t = {k: le_tabnet(os.path.join(D, v)) for k, v in arq.items()}

# Motociclistas (V20-V39) por município, 2015-2025: um arquivo por ano e por local (linha Município, coluna mês).
# Substitui as extrações anuais de 2019-2025; o único ano ausente (residência, 2022) vem da extração anual.
def le_tabnet_mensal(caminho, ano):
    txt = open(caminho, encoding="latin1").read().splitlines()
    ini = next(i for i, l in enumerate(txt) if l.startswith('"Munic'))
    out = []
    for l in txt[ini + 1:]:
        if l.startswith('"Total') or not l.startswith('"'): break
        c = l.strip().split(";")
        out.append({"rotulo": c[0].strip('"'), "cod6": c[0].strip('"')[:6], "ano": ano,
                    "obitos": 0 if c[-1].strip() in ("-", "") else int(c[-1])})
    return pd.DataFrame(out)
DM = os.path.join(D, "municipios_sp_V20-V39_por_ano")
for local, k in (("ocorrencia", "sp_moto_oco"), ("residencia", "sp_moto_res")):
    partes = []
    for f in sorted(glob.glob(os.path.join(DM, f"*_{local}_municipios_meses_*.csv"))):
        partes.append(le_tabnet_mensal(f, int(re.search(r"(\d{4})\.csv$", f).group(1))))
    novo = pd.concat(partes)
    falta = sorted(set(t[k].ano) - set(novo.ano))
    t[k] = pd.concat([novo, t[k][t[k].ano.isin(falta)]]).sort_values(["ano", "cod6"])
    print(k, "anos:", sorted(t[k].ano.unique()), "| complementados pela extração anual:", falta)
abc6 = {k[:6]: v for k, v in ABC.items()}
out = []
out.append(t["brasil_total"].groupby("ano").obitos.sum().rename("brasil_total"))
for k in ("sp_total_oco", "sp_total_res", "sp_moto_oco", "sp_moto_res"):
    out.append(t[k][t[k].cod6 == "355030"].groupby("ano").obitos.sum().rename("capital_" + k[3:]))
ser = pd.concat(out, axis=1).reset_index()
ser.to_csv(os.path.join(PROC, "sim_series_anuais.csv"), sep=";", index=False)
print(ser.to_string(index=False))
abc = []
for k in ("sp_moto_oco", "sp_moto_res", "sp_total_oco", "sp_total_res"):
    d = t[k][t[k].cod6.isin(abc6)].copy(); d["mun"] = d.cod6.map(abc6); d["serie"] = k[3:]
    abc.append(d[["mun", "ano", "serie", "obitos"]])
abc = pd.concat(abc)
abc.to_csv(os.path.join(PROC, "sim_abc_municipios.csv"), sep=";", index=False)
m = abc[abc.serie.str.startswith("moto")].pivot_table(index="mun", columns="serie", values="obitos", aggfunc="sum")
m["saldo_pct"] = (100 * (m.moto_oco / m.moto_res - 1)).round(1)
print(m, "\nABC 2019-2025: ocorrência", m.moto_oco.sum(), "residência", m.moto_res.sum(),
      "saldo %.1f%%" % (100 * (m.moto_oco.sum() / m.moto_res.sum() - 1)))


# ---- Brasil, motociclistas e ocupantes de triciclo (V20-V39), por residência
# Um arquivo do TabNet por ano (linha Município, coluna Grupo CID-10). O total nacional é a linha "Total".
import glob
def total_tabnet(caminho):
    """Devolve (V20-V29, V30-V39, total). Aceita a tabela com colunas por grupo CID (linha Município)
    ou com linhas por categoria CID (V20 ... V39), formato do arquivo de 2018."""
    txt = open(caminho, encoding="latin1").read().splitlines()
    cab = next(l for l in txt if l.startswith('"Munic') or l.startswith('"Categoria'))
    num = lambda x: 0 if x.strip() in ("-", "") else int(x)
    tot = next(l for l in txt if l.startswith('"Total"')).strip().split(";")[1:]
    if cab.startswith('"Munic'):
        return num(tot[0]), num(tot[1]), num(tot[-1])
    g = {"V2": 0, "V3": 0}
    for l in txt:
        m = re.match(r'^"(V[23])\d', l)
        if m: g[m.group(1)] += num(l.strip().split(";")[-1])
    assert g["V2"] + g["V3"] == num(tot[-1]), caminho
    return g["V2"], g["V3"], num(tot[-1])
bm = []
for f in sorted(glob.glob(os.path.join(D, "brasil_V20-V39_residencia_por_ano", "*.csv"))):
    v = total_tabnet(f)
    bm.append({"ano": int(re.search(r"(\d{4})\.csv$", f).group(1)), "V20_V29": v[0], "V30_V39": v[1], "obitos_V20_V39": v[2]})
bm = pd.DataFrame(bm).sort_values("ano")
bm.to_csv(os.path.join(PROC, "sim_brasil_motociclistas_anual.csv"), sep=";", index=False)
print(bm.to_string(index=False))

# ---- Estado de SP, motociclistas (V20-V39): um arquivo por ano e por local (residência, ocorrência),
# linhas por categoria CID e colunas por mês; o total estadual é a última coluna da linha "Total".
ufs = []
for f in sorted(glob.glob(os.path.join(D, "estado_sp_V20-V39_por_ano", "*.csv"))):
    m = re.search(r"_(residencia|ocorrencia)_categorias_meses_(\d{4})\.csv$", f)
    v = total_tabnet(f)
    ufs.append({"ano": int(m.group(2)), "local": m.group(1), "obitos_V20_V39": v[2]})
uf = pd.DataFrame(ufs).pivot(index="ano", columns="local", values="obitos_V20_V39").add_prefix("estado_sp_").reset_index()
uf.to_csv(os.path.join(PROC, "sim_estado_sp_motociclistas_anual.csv"), sep=";", index=False)
print(uf.to_string(index=False))

# ---- SIH/SUS, internações de motociclistas (V20-V29) e ocupantes de triciclo (V30-V39), Brasil e recortes
# Colunas por ano/mês de atendimento; local de internação. Complementar: não entra no texto da v30.
def le_sih(caminho):
    txt = open(caminho, encoding="latin1").read().splitlines()
    ini = next(i for i, l in enumerate(txt) if l.startswith('"Munic'))
    linhas = [txt[ini]]
    for l in txt[ini + 1:]:
        if not l.startswith('"'): break
        linhas.append(l)
    df = pd.read_csv(io.StringIO("\n".join(linhas)), sep=";", dtype=str).drop(columns=["Total"], errors="ignore")
    df = df.rename(columns={df.columns[0]: "rotulo"})
    df["cod6"] = df.rotulo.str.extract(r"^\s*(\d{6})")
    df.loc[df.rotulo == "Total", "cod6"] = "BR"
    df = df.melt(id_vars=["rotulo", "cod6"], var_name="mes", value_name="internacoes")
    df["internacoes"] = pd.to_numeric(df.internacoes.replace("-", "0"), errors="coerce").fillna(0).astype(int)
    df["ano"] = df.mes.str[:4].astype(int)
    return df
DS = os.path.join(RAW, "sih")
sih = []
for g, f in (("V20_V29", "tabnet_sih_brasil_V20-V29_internacoes_municipio_mes_2015-2026.csv"),
             ("V30_V39", "tabnet_sih_brasil_V30-V39_internacoes_municipio_mes_2015-2026.csv")):
    d = le_sih(os.path.join(DS, f))
    recorte = {"brasil": d.cod6 == "BR", "estado_sp": d.cod6.fillna("").str.startswith("35"),
               "capital": d.cod6 == "355030", "abc": d.cod6.isin(abc6)}
    for r, m in recorte.items():
        s = d[m].groupby("ano").internacoes.sum().rename("internacoes").reset_index(); s["grupo"] = g; s["recorte"] = r
        sih.append(s)
sih = pd.concat(sih).pivot_table(index=["recorte", "ano"], columns="grupo", values="internacoes", aggfunc="sum").fillna(0).astype(int).reset_index()
sih = sih[sih.ano >= 2015]
sih["internacoes_V20_V39"] = sih.V20_V29 + sih.V30_V39
sih.to_csv(os.path.join(PROC, "sih_internacoes_motociclistas_anual.csv"), sep=";", index=False)
print(sih[sih.recorte == "brasil"].to_string(index=False))

# ---- Volume e severidade, Brasil: óbitos (SIM, residência) por 100 internações no SUS (SIH, local de internação)
vs = sih[sih.recorte == "brasil"][["ano", "internacoes_V20_V39"]].merge(bm[["ano", "obitos_V20_V39"]], on="ano")
vs["recorte"] = "brasil"
ve = sih[sih.recorte == "estado_sp"][["ano", "internacoes_V20_V39"]].merge(
    uf[["ano", "estado_sp_residencia"]].rename(columns={"estado_sp_residencia": "obitos_V20_V39"}), on="ano")
ve["recorte"] = "estado_sp"
vs = pd.concat([vs, ve])
vs["obitos_por_100_internacoes"] = (100 * vs.obitos_V20_V39 / vs.internacoes_V20_V39).round(2)
vs.to_csv(os.path.join(PROC, "volume_severidade.csv"), sep=";", index=False)
print(vs.to_string(index=False))
