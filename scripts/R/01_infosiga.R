# 01_infosiga.R: mesmas definições do script Python (óbito = FATAL; vítima = gravidade diferente de ILESO e de
# NAO DISPONIVEL; motociclista = modo_transporte_vitima MOTOCICLETA; ano do sinistro; capital = 3550308).
source("scripts/R/00_config.R")
dir_inf <- Sys.getenv("INFOSIGA_DIR", file.path(RAW, "infosiga"))
le <- function(padrao, cols) rbindlist(lapply(sort(list.files(dir_inf, padrao, full.names = TRUE)), function(f)
  fread(f, sep = ";", encoding = "Latin-1", select = cols, colClasses = "character", showProgress = FALSE)))
pes <- le("^pessoas_", c("id_sinistro", "cod_ibge", "modo_transporte_vitima", "gravidade_lesao", "ano_sinistro"))
sin <- le("^sinistros_", c("id_sinistro", "ano_sinistro", "turno", "logradouro", "municipio", "qtd_motocicleta"))
pes[, `:=`(ano = as.integer(ano_sinistro), g = trimws(gravidade_lesao))]
pes[, `:=`(fatal = g == "FATAL", vitima = !is.na(g) & g != "" & !(g %in% c("ILESO", "NAO DISPONIVEL")),
           moto = trimws(modo_transporte_vitima) == "MOTOCICLETA", cap = trimws(cod_ibge) == CAPITAL)]
ser <- pes[, .(estado_obitos = sum(fatal), estado_moto = sum(fatal & moto), estado_vitimas_moto = sum(vitima & moto),
               capital_obitos = sum(fatal & cap), capital_moto = sum(fatal & cap & moto)), by = ano][order(ano)]
fwrite(ser, file.path(PROC, "infosiga_series_anuais.csv"), sep = ";"); print(ser)
s1 <- unique(sin[, .(id_sinistro, turno = toupper(trimws(turno)))], by = "id_sinistro")
tur <- merge(pes[moto & ano >= 2019], s1, by = "id_sinistro", all.x = TRUE)[, .(vitimas = sum(vitima), obitos = sum(fatal)), by = turno][order(turno)]
fwrite(tur, file.path(PROC, "infosiga_turno_moto.csv"), sep = ";"); print(tur)
sin[, `:=`(ano = as.integer(ano_sinistro), qm = suppressWarnings(as.numeric(qtd_motocicleta)), lg = toupper(logradouro))]
sin[is.na(qm), qm := 0]
cor <- rbind(
  sin[trimws(municipio) == "SAO BERNARDO DO CAMPO" & grepl("LIONS", lg) & qm > 0 & ano >= 2019,
      .(corredor = "Av. Lions (São Bernardo do Campo)", sinistros_com_moto = uniqueN(id_sinistro)), by = ano],
  sin[trimws(municipio) == "SANTO ANDRE" & grepl("PRESTES MAIA", lg) & qm > 0 & ano >= 2019,
      .(corredor = "Av. Prestes Maia (Santo André)", sinistros_com_moto = uniqueN(id_sinistro)), by = ano])
setcolorder(cor, c("corredor", "ano")); setorder(cor, corredor, ano)
fwrite(cor, file.path(PROC, "infosiga_corredores_abc.csv"), sep = ";"); print(dcast(cor, ano ~ corredor))
