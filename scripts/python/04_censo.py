"""04_censo.py: rendimento nominal médio mensal do responsável pelo domicílio (Censo 2022, V06004) por município,
e junção com IVS 2010 (Atlas da Vulnerabilidade Social, Ipea) e com os indicadores do DETRAN para o ABC."""
import os
import pandas as pd
from scipy import stats
from config import RAW, PROC, ABC
rr = pd.read_csv(os.path.join(RAW, "censo", "Agregados_por_municipios_renda_responsavel_BR.csv"), sep=";", dtype=str, encoding="latin1")
rr["renda22"] = pd.to_numeric(rr.V06004.str.replace(",", "."), errors="coerce")
rr[["CD_MUN", "NM_MUN", "renda22"]].to_csv(os.path.join(PROC, "censo2022_renda_responsavel_municipios.csv"), sep=";", index=False)
abc = rr[rr.CD_MUN.isin(ABC)][["CD_MUN", "renda22"]].assign(mun=lambda d: d.CD_MUN.map(ABC))
ivs = pd.read_csv(os.path.join(RAW, "ivs", "abc_renda2010_ivs2010.csv"), sep=";", decimal=".")
# Dimensões do IVS 2010 (Atlas da Vulnerabilidade Social, base bruta do Ipea para São Paulo, aba Município,
# recorte total de cor, sexo e situação de domicílio). Código de 6 dígitos = 6 primeiros do código IBGE.
at = pd.read_excel(os.path.join(RAW, "ivs", "atlasivs_dadosbrutos_Sao_Paulo_v2.xlsx"), sheet_name="Município", dtype=str)
at = at[(at.ano == "2010") & (at.label_cor == "Total Cor") & (at.label_sexo == "Total Sexo")
        & at.label_sit_dom.str.startswith("Total")]
cod6 = {k[:6]: v for k, v in ABC.items()}
dims = ["ivs", "ivs_infraestrutura_urbana", "ivs_capital_humano", "ivs_renda_e_trabalho"]
at = at[at.Municipio_6digt.isin(cod6)].assign(mun=lambda d: d.Municipio_6digt.map(cod6))
for c in dims: at[c] = pd.to_numeric(at[c].str.replace(",", "."))
at = at[["mun"] + dims].rename(columns={"ivs": "ivs_atlas", "ivs_infraestrutura_urbana": "ivs_infra",
                                         "ivs_capital_humano": "ivs_cap_humano", "ivs_renda_e_trabalho": "ivs_renda_trab"})
at.to_csv(os.path.join(PROC, "abc_ivs2010_dimensoes.csv"), sep=";", index=False)
ivs = ivs.merge(at, on="mun")
assert (ivs.ivs2010 - ivs.ivs_atlas).abs().max() < 0.001
det = pd.read_csv(os.path.join(PROC, "detran_abc.csv"), sep=";")
b = abc.merge(ivs, on="mun").merge(det, on=["mun"], suffixes=("", "_d"))
b.to_csv(os.path.join(PROC, "abc_base_analitica.csv"), sep=";", index=False)
def cor(x, y, rot):
    p, pp = stats.pearsonr(b[x], b[y]); s, sp = stats.spearmanr(b[x], b[y])
    print(f"{rot:<28} Pearson {p:+.2f} (p={pp:.3f})  Spearman {s:+.2f} (p={sp:.3f})  n={len(b)}")
    return dict(par=rot, pearson=p, p_pearson=pp, spearman=s, p_spearman=sp, n=len(b))
res = [cor("renda22", "frota_pct", "renda 2022 x % motos"), cor("ivs2010", "frota_pct", "IVS 2010 x % motos"),
       cor("renda22", "ivs2010", "renda 2022 x IVS 2010"), cor("renda22", "pct_ear", "renda 2022 x % EAR"),
       cor("ivs2010", "pct_ear", "IVS 2010 x % EAR"),
       cor("ivs_cap_humano", "frota_pct", "IVS capital humano x % motos"), cor("ivs_infra", "frota_pct", "IVS infraestrutura x % motos"),
       cor("ivs_renda_trab", "frota_pct", "IVS renda e trabalho x % motos"), cor("ivs_cap_humano", "pct_ear", "IVS capital humano x % EAR")]
pd.DataFrame(res).round(4).to_csv(os.path.join(PROC, "abc_correlacoes.csv"), sep=";", index=False)
