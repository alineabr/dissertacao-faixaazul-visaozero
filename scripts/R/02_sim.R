# 02_sim.R: lê as tabelas do TabNet/SIM (descarta a linha Total; '-' vale zero).
source("scripts/R/00_config.R")
le_tabnet <- function(f) {
  x <- readLines(f, encoding = "latin1", warn = FALSE); x <- iconv(x, "latin1", "UTF-8")
  i <- grep('^"Munic', x)[1]; fim <- which(grepl('^"Total', x) & seq_along(x) > i)[1] - 1
  d <- fread(text = x[i:fim], sep = ";", colClasses = "character")
  setnames(d, 1, "rotulo"); d[, Total := NULL]; d[, cod6 := sub('^\\s*(\\d{6}).*', '\\1', rotulo)]
  d <- melt(d, id.vars = c("rotulo", "cod6"), variable.name = "ano", value.name = "obitos")
  d[, `:=`(ano = as.integer(as.character(ano)), obitos = as.integer(ifelse(obitos == "-", "0", obitos)))]
  d[is.na(obitos), obitos := 0L]; d
}
D <- file.path(RAW, "sim")
t <- list(brasil_total = le_tabnet(file.path(D, "tabnet_sim_brasil_V01-V89_residencia_municipios_2015-2026.csv")),
          sp_total_oco = le_tabnet(file.path(D, "tabnet_sim_sp_V01-V89_ocorrencia_municipios_2015-2026.csv")),
          sp_total_res = le_tabnet(file.path(D, "tabnet_sim_sp_V01-V89_residencia_municipios_2015-2026.csv")),
          sp_moto_oco  = le_tabnet(file.path(D, "tabnet_sim_sp_V20-V39_ocorrencia_municipios_2019-2025.csv")),
          sp_moto_res  = le_tabnet(file.path(D, "tabnet_sim_sp_V20-V39_residencia_municipios_2019-2025.csv")))
# Motociclistas por município, 2015-2025: arquivos mensais por ano; ano ausente vem da extração anual
le_mensal <- function(f) {
  l <- iconv(readLines(f, encoding = "latin1", warn = FALSE), "latin1", "UTF-8")
  i <- grep('^"Munic', l)[1]; l <- l[(i + 1):length(l)]
  l <- l[seq_len(which(!startsWith(l, '"') | startsWith(l, '"Total'))[1] - 1)]
  z <- strsplit(l, ";")
  data.table(rotulo = gsub('"', "", sapply(z, `[`, 1)), ano = as.integer(sub(".*_(\\d{4})\\.csv$", "\\1", f)),
             obitos = sapply(z, function(v) { x <- trimws(v[length(v)]); if (x %in% c("-", "")) 0L else as.integer(x) }))[, cod6 := substr(rotulo, 1, 6)]
}
DM <- file.path(D, "municipios_sp_V20-V39_por_ano")
for (par in list(c("ocorrencia", "sp_moto_oco"), c("residencia", "sp_moto_res"))) {
  novo <- rbindlist(lapply(list.files(DM, paste0("_", par[1], "_municipios_meses_"), full.names = TRUE), le_mensal))
  ant <- t[[par[2]]][!(ano %in% novo$ano), .(rotulo, cod6, ano, obitos)]
  t[[par[2]]] <- rbind(novo[, .(rotulo, cod6, ano, obitos)], ant)
}
ser <- t$brasil_total[, .(brasil_total = sum(obitos)), by = ano]
for (k in c("sp_total_oco", "sp_total_res", "sp_moto_oco", "sp_moto_res")) {
  a <- t[[k]][cod6 == "355030", .(v = sum(obitos)), by = ano]; setnames(a, "v", paste0("capital_", sub("sp_", "", k)))
  ser <- merge(ser, a, by = "ano", all.x = TRUE)
}
fwrite(ser, file.path(PROC, "sim_series_anuais.csv"), sep = ";"); print(ser)
abc6 <- setNames(ABC, substr(names(ABC), 1, 6))
abc <- rbindlist(lapply(c("sp_moto_oco", "sp_moto_res", "sp_total_oco", "sp_total_res"), function(k)
  t[[k]][cod6 %in% names(abc6), .(mun = abc6[cod6], ano, serie = sub("sp_", "", k), obitos)]))
fwrite(abc, file.path(PROC, "sim_abc_municipios.csv"), sep = ";")
m <- dcast(abc[grepl("^moto", serie)], mun ~ serie, value.var = "obitos", fun.aggregate = sum)
m[, saldo_pct := round(100 * (moto_oco / moto_res - 1), 1)]; print(m)
cat(sprintf("ABC 2015-2025: ocorrência %d, residência %d, saldo %.1f%%\n", sum(m$moto_oco), sum(m$moto_res), 100 * (sum(m$moto_oco) / sum(m$moto_res) - 1)))

# ---- Brasil, motociclistas e ocupantes de triciclo (V20-V39), por residência: um arquivo por ano, linha "Total"
arqs <- list.files(file.path(RAW, "sim", "brasil_V20-V39_residencia_por_ano"), pattern = "\\.csv$", full.names = TRUE)
num <- function(x) { x <- trimws(x); ifelse(x %in% c("-", ""), 0L, suppressWarnings(as.integer(x))) }
bm <- rbindlist(lapply(arqs, function(f) {
  l <- iconv(readLines(f, encoding = "latin1", warn = FALSE), "latin1", "UTF-8")
  tot <- strsplit(l[startsWith(l, "\"Total\"")][1], ";")[[1]][-1]
  if (any(startsWith(l, "\"Categoria"))) {   # formato de 2018: linhas por categoria CID
    cat <- l[grepl('^"V[23][0-9]', l)]
    v <- num(sapply(strsplit(cat, ";"), function(z) z[length(z)]))
    g2 <- sum(v[startsWith(cat, '"V2')]); g3 <- sum(v[startsWith(cat, '"V3')])
  } else { g2 <- num(tot[1]); g3 <- num(tot[2]) }
  data.table(ano = as.integer(sub(".*(\\d{4})\\.csv$", "\\1", f)), V20_V29 = g2, V30_V39 = g3, obitos_V20_V39 = num(tot[length(tot)]))
}))[order(ano)]
fwrite(bm, file.path(PROC, "sim_brasil_motociclistas_anual.csv"), sep = ";")
print(bm)

# ---- Estado de SP, motociclistas (V20-V39), por residência e por ocorrência: um arquivo por ano
arqs <- list.files(file.path(RAW, "sim", "estado_sp_V20-V39_por_ano"), pattern = "\\.csv$", full.names = TRUE)
uf <- rbindlist(lapply(arqs, function(f) {
  l <- iconv(readLines(f, encoding = "latin1", warn = FALSE), "latin1", "UTF-8")
  tot <- strsplit(l[startsWith(l, "\"Total\"")][1], ";")[[1]]
  data.table(ano = as.integer(sub(".*_(\\d{4})\\.csv$", "\\1", f)),
             local = sub(".*_(residencia|ocorrencia)_.*", "\\1", f), obitos = num(tot[length(tot)]))
}))
uf <- dcast(uf, ano ~ paste0("estado_sp_", local), value.var = "obitos")
fwrite(uf, file.path(PROC, "sim_estado_sp_motociclistas_anual.csv"), sep = ";")
print(uf)
