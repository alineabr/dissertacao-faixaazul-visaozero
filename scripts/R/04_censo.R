# 04_censo.R: rendimento médio do responsável (Censo 2022, V06004), IVS 2010 e correlações no ABC (n = 7).
source("scripts/R/00_config.R")
rr <- fread(file.path(RAW, "censo", "Agregados_por_municipios_renda_responsavel_BR.csv"), sep = ";", encoding = "Latin-1", colClasses = "character")
rr[, renda22 := as.numeric(sub(",", ".", V06004))]
abc <- rr[CD_MUN %in% names(ABC), .(CD_MUN, mun = ABC[CD_MUN], renda22)]
ivs <- fread(file.path(RAW, "ivs", "abc_renda2010_ivs2010.csv"), sep = ";")
# Dimensões do IVS 2010 (base bruta do Atlas, aba Município, recorte total)
at <- as.data.table(readxl::read_excel(file.path(RAW, "ivs", "atlasivs_dadosbrutos_Sao_Paulo_v2.xlsx"), sheet = grep("^Munic", readxl::excel_sheets(file.path(RAW, "ivs", "atlasivs_dadosbrutos_Sao_Paulo_v2.xlsx")), value = TRUE), col_types = "text"))
at <- at[ano == "2010" & label_cor == "Total Cor" & label_sexo == "Total Sexo" & startsWith(label_sit_dom, "Total")]
cod6 <- setNames(ABC, substr(names(ABC), 1, 6))
at <- at[Municipio_6digt %in% names(cod6), .(mun = cod6[Municipio_6digt],
  ivs_infra = as.numeric(sub(",", ".", ivs_infraestrutura_urbana)), ivs_cap_humano = as.numeric(sub(",", ".", ivs_capital_humano)),
  ivs_renda_trab = as.numeric(sub(",", ".", ivs_renda_e_trabalho)))]
fwrite(at, file.path(PROC, "abc_ivs2010_dimensoes.csv"), sep = ";")
ivs <- merge(ivs, at, by = "mun")
det <- fread(file.path(PROC, "detran_abc.csv"), sep = ";")
b <- merge(merge(abc, ivs, by = "mun"), det, by = "mun")
fwrite(b, file.path(PROC, "abc_base_analitica.csv"), sep = ";")
cor2 <- function(x, y, rot) {
  p <- cor.test(b[[x]], b[[y]]); s <- suppressWarnings(cor.test(b[[x]], b[[y]], method = "spearman"))
  cat(sprintf("%-26s Pearson %+.2f (p=%.3f)  Spearman %+.2f (p=%.3f)  n=%d\n", rot, p$estimate, p$p.value, s$estimate, s$p.value, nrow(b)))
  data.table(par = rot, pearson = p$estimate, p_pearson = p$p.value, spearman = s$estimate, p_spearman = s$p.value, n = nrow(b))
}
res <- rbind(cor2("renda22", "frota_pct", "renda 2022 x % motos"), cor2("ivs2010", "frota_pct", "IVS 2010 x % motos"),
             cor2("renda22", "ivs2010", "renda 2022 x IVS 2010"), cor2("renda22", "pct_ear", "renda 2022 x % EAR"),
             cor2("ivs2010", "pct_ear", "IVS 2010 x % EAR"),
             cor2("ivs_cap_humano", "frota_pct", "IVS capital humano x % motos"), cor2("ivs_infra", "frota_pct", "IVS infraestrutura x % motos"),
             cor2("ivs_renda_trab", "frota_pct", "IVS renda e trabalho x % motos"), cor2("ivs_cap_humano", "pct_ear", "IVS capital humano x % EAR"))
fwrite(res, file.path(PROC, "abc_correlacoes.csv"), sep = ";")
