# 03_detran.R: frota ativa (motociclo + motoneta) e condutores habilitados (DETRAN-SP, out/2026).
source("scripts/R/00_config.R")
D <- file.path(RAW, "detran")
fr <- fread(file.path(D, "detran_frota_ativa_municipios_202610.csv"), sep = ";")
hb <- fread(file.path(D, "detran_condutores_habilitados_municipios_202610.csv"), sep = ";")
est <- fread(file.path(D, "detran_condutores_estado_202610.csv"), sep = ";")
abc <- merge(fr[mun %in% ABC], hb, by = "mun"); setnames(abc, "pct", "frota_pct")
fwrite(abc, file.path(PROC, "detran_abc.csv"), sep = ";")
print(abc[, .(mun, frota_pct = round(frota_pct, 1), pct_catA = round(pct_catA, 1), pct_ear = round(pct_ear, 1))])
cat(sprintf("média estadual %.1f%% | ABC agregado %.1f%% | ABC cat.A %.1f%% | cat.A com EAR %.1f%% | Estado cat.A %.1f%% EAR %.1f%%\n",
            100 * sum(fr$moto) / sum(fr$total), 100 * sum(abc$moto) / sum(abc$total), 100 * sum(abc$catA) / sum(abc$condutores),
            100 * sum(abc$catA_ear) / sum(abc$catA), est$pct_catA, est$pct_ear))
