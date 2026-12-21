# 05_tipologia.R: recalcula a posição de cada julgamento (aba 18 do instrumento) e as proporções das Figuras 9 e 10.
# Usa a posição das colunas, e não os nomes acentuados, para funcionar em qualquer locale.
source("scripts/R/00_config.R"); suppressPackageStartupMessages(library(readxl))
arq <- tail(sort(list.files(file.path(RAIZ, "instrumento"), "INSTRUMENTO-UNICO_v.*xlsx$", full.names = TRUE)), 1)
abas <- excel_sheets(arq)
t <- as.data.table(read_excel(arq, sheet = grep("^18_", abas, value = TRUE), skip = 2, col_types = "text"))[, 1:8]
setnames(t, c("id", "documento", "camada", "esfera", "data", "principio", "D", "O"))
t <- t[grepl("^[IAM]-[0-9]+", id)]
Dn <- suppressWarnings(as.numeric(t$D)); On <- suppressWarnings(as.numeric(t$O))
t[, posicao := fifelse(D == "NA" | O == "NA", "Não aplicável", fifelse(On == -1, "Invertido",
               fifelse(Dn >= 1 & On >= 1, "Acoplado", fifelse(Dn >= 1 & On == 0, "Cerimonial",
               fifelse(Dn == 0 & On >= 1, "Tácito", "Ausente")))))]
t[, principio := sub("\\..*", "", principio)]
fwrite(t, file.path(PROC, "tipologia_aderencia.csv"), sep = ";")
m <- as.data.table(read_excel(arq, sheet = grep("^27_", abas, value = TRUE), skip = 2, col_types = "text"))
m <- m[grepl("^M-", m[[1]]), 6:11]
prop <- function(p, g) { n <- sum(p != "Não aplicável"); data.table(grupo = g, n = n,
  aproximacao = 100 * sum(p %in% c("Acoplado", "Tácito", "Alinhado")) / n, cerimonial = 100 * sum(p == "Cerimonial") / n,
  ausente = 100 * sum(p == "Ausente") / n, invertido = 100 * sum(p == "Invertido") / n) }
r <- rbind(prop(t[esfera == "Executivo municipal (SP)", posicao], "Executivo municipal (SP)"),
           prop(t[esfera == "Executivo federal", posicao], "Executivo federal"),
           prop(t[grepl("^Legislativo", esfera), posicao], "Legislativo municipal (BH)"),
           prop(t[camada != "Institucional", posicao], "Avaliações acadêmicas"),
           prop(unlist(m), "Imprensa"))
fwrite(r, file.path(PROC, "tipologia_proporcoes.csv"), sep = ";"); print(r, digits = 3)
print(table(t[id %in% c("I-012", "I-023", "I-024", "I-027", "I-021", "I-020"), posicao]))
