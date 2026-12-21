# 00_config.R: caminhos e convenções comuns. Rode os scripts a partir da raiz do repositório:
#   Rscript scripts/R/01_infosiga.R   (e assim por diante)
suppressPackageStartupMessages({ library(data.table) })
RAIZ <- normalizePath(".")
RAW  <- file.path(RAIZ, "data", "raw")
PROC <- file.path(RAIZ, "data", "processed", "R")   # saídas do R ficam em subpasta própria, para comparação com o Python
dir.create(PROC, recursive = TRUE, showWarnings = FALSE)
ABC <- c("3513801" = "DIADEMA", "3529401" = "MAUA", "3543303" = "RIBEIRAO PIRES", "3544103" = "RIO GRANDE DA SERRA",
         "3547809" = "SANTO ANDRE", "3548708" = "SAO BERNARDO DO CAMPO", "3548807" = "SAO CAETANO DO SUL")
CAPITAL <- "3550308"
