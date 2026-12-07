# Runs the 29-year unified 16-state RBI Factory GFCF analysis (1995-96 to 2023-24)
# on Core 5 (capex, deficit, credit, growth, prod; power dropped since it starts in 2004-05).
# Run from project folder after code/08_long_panel_1995_2023.py.
suppressMessages(library(fixest))
suppressWarnings(invisible(capture.output(source("code/03_models.R"))))  # gives wild()

dir <- file.path(Sys.getenv("USERPROFILE", Sys.getenv("HOME")), "cmie_data")
d <- read.csv(file.path(dir, "panel_1993_2023.csv"))
c5 <- c("capex", "deficit", "credit", "growth", "prod")

run5 <- function(name, data) {
  df <- data[complete.cases(data[c("factory", c5)]), ]
  f <- as.formula(paste("factory ~", paste(c5, collapse = " + "), "| state + year"))
  m <- feols(f, df, cluster = ~state)
  w <- wild(df$factory, as.matrix(df[c5]), df$state, df$year)
  r <- data.frame(
    model = name, variable = c5, n = nobs(m), states = length(unique(df$state)),
    coef = coef(m)[c5], se = se(m)[c5],
    p_clustered = pvalue(m)[c5], p_wild = w$table[, 3],
    effect = coef(m)[c5] * w$sdx, within_r2 = r2(m, "wr2"), total_r2 = r2(m, "r2")
  )
  r <- r[order(-abs(r$effect)), ]
  r$rank <- seq_len(nrow(r))
  r
}

m1 <- merge(d[c("state", "year", "factory")], transform(d[c("state", "year", c5)], year = year + 1), by = c("state", "year"))
m2 <- merge(d[c("state", "year", "factory")], transform(d[c("state", "year", c5)], year = year + 2), by = c("state", "year"))
m1_c <- m1
m1_c$factory <- pmin(m1_c$factory, quantile(m1_c$factory, 0.95, na.rm = TRUE))

# Mundlak 1995-2022 balanced
dm <- m1[m1$year <= 2022 & complete.cases(m1[c("factory", c5)]), ]
for (v in c5) {
  dm[[paste0(v, "_b")]] <- ave(dm[[v]], dm$state)
  dm[[paste0(v, "_w")]] <- dm[[v]] - dm[[paste0(v, "_b")]]
}
allm <- c(paste0(c5, "_w"), paste0(c5, "_b"))
mm <- feols(as.formula(paste("factory ~", paste(allm, collapse = " + "), "| year")), dm, cluster = ~state)
wm <- wild(dm$factory, as.matrix(dm[allm]), dm$state, dm$year, fe = data.frame(dm$year))
mund5 <- data.frame(
  model = "Mundlak 1995-2022 balanced", variable = allm, n = nobs(mm), states = 16,
  coef = coef(mm)[allm], se = se(mm)[allm],
  p_clustered = pvalue(mm)[allm], p_wild = wm$table[, 3],
  effect = coef(mm)[allm] * wm$sdx, within_r2 = r2(mm, "wr2"), total_r2 = r2(mm, "r2"),
  rank = rank(-abs(coef(mm)[allm] * wm$sdx))
)

# 16-state Leave-one-out
df_f <- m1[complete.cases(m1[c("factory", c5)]), ]
loo5 <- do.call(rbind, lapply(sort(unique(df_f$state)), function(s) {
  r <- run5(paste("LOO without", s), df_f[df_f$state != s, ])
  r[r$variable == "prod", ]
}))
stopifnot(all(loo5$p_wild < 0.05))

res_long <- rbind(
  run5("Full 1995-2023 (t-1): Core 5", m1),
  run5("Full 1995-2022 balanced (t-1): Core 5", m1[m1$year <= 2022, ]),
  run5("Full 1995-2023 excl COVID 2020 (t-1): Core 5", m1[m1$year != 2020, ]),
  run5("Full 1995-2023 capped 95th pct (t-1): Core 5", m1_c),
  run5("Full 1995-2023 (t-2): Core 5", m2),
  run_early <- run5("Early decade 1995-2004 (t-1): Core 5", m1[m1$year <= 2004, ]),
  run5("Recent decades 2005-2023 (t-1): Core 5", m1[m1$year >= 2005, ]),
  mund5,
  loo5
)
write.csv(res_long, "results/long_1995_2023_results.csv", row.names = FALSE)
cat("09_long_panel_models.R completed successfully. LOO < 0.05:", sum(loo5$p_wild < 0.05), "/ 16\n")
