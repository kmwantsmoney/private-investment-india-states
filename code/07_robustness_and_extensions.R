# Consolidated robustness checks and extended experiments:
#   1. Denominator trap & CMIE smoothing (exp_denominator_fix.csv)
#   2. Extra policy variables: SOTR, T&D losses, BRAP, EFSI 2013, Highways/Rail (exp_extra_vars.csv)
#   3. Extended lags (t-1..t-5, avg lags) & Public Capital Stock / cumulative capex (exp_lags_and_capex.csv)
#   4. Objective k-means clusters, pooled interactions, & ML CV benchmarks (exp_clusters_and_ml.csv)
#   5. Medium- & long-run overview: 5-yr blocks, 10/14-yr differences, 19-state averages, trend FE (exp_medium_long_run.csv)
# Run from project folder after 06_refined_model.R.
suppressMessages({library(fixest); library(rpart); library(mgcv)})
suppressWarnings(invisible(capture.output(source("code/03_models.R"))))  # gives p, x, wild()

dir <- file.path(Sys.getenv("USERPROFILE", Sys.getenv("HOME")), "cmie_data")
g <- read.csv(file.path(dir, "panel_refined.csv"))
sp <- read.csv("data/extra/india_state_panel_2004_2022.csv")
eodb <- read.csv("data/extra/india_state_eodb_brap_efsi.csv")
xn <- names(x)
core6 <- c("capex", "deficit", "credit", "growth", "power", "prod")

pm <- p[p$main19, ]
pm <- pm[order(pm$state, pm$year), ]
g <- g[order(g$state, g$year), ]

run_table <- function(name, outcome, data, vars, fe_str = "state + year") {
  df <- data[complete.cases(data[c(outcome, vars)]), ]
  f <- as.formula(paste(outcome, "~", paste(vars, collapse = " + "), "|", fe_str))
  m <- feols(f, df, cluster = ~state)
  fe_df <- if (fe_str == "year") data.frame(df$year) else if (fe_str == "state") data.frame(df$state) else data.frame(df$state, df$year)
  w <- wild(df[[outcome]], as.matrix(df[vars]), df$state, df$year, fe = fe_df)
  r <- data.frame(
    test = name, variable = vars, n = nobs(m), states = length(unique(df$state)),
    coef = coef(m)[vars], se = se(m)[vars],
    p_clustered = pvalue(m)[vars], p_wild = w$table[, 3],
    effect = coef(m)[vars] * w$sdx, within_r2 = r2(m, "wr2"), total_r2 = r2(m, "r2")
  )
  r <- r[order(-abs(r$effect)), ]
  r$rank <- seq_len(nrow(r))
  r
}

# --- 1. Denominator fix & CMIE smoothing ---
pdftotext <- Sys.which("pdftotext")
if (pdftotext == "") pdftotext <- "C:/Program Files/Git/mingw64/bin/pdftotext.exe"
hb <- list.files("data/rbi", "^HSIS.*pdf$", full.names = TRUE)
clean_st <- function(z) {
  z <- gsub("&", "and", z)
  z <- trimws(gsub(" +", " ", gsub("[^A-Za-z ]", "", z)))
  z <- sub("^NCT (of )?", "", z)
  z[z == "Chattisgarh"] <- "Chhattisgarh"
  z
}
t1 <- system2(pdftotext, c("-raw", "-f", 15, "-l", 15, shQuote(hb), "-"), stdout = TRUE)
pop_rows <- lapply(t1, function(line) {
  w <- strsplit(trimws(line), " +")[[1]]; k <- length(w) - 7
  if (k < 1) return(NULL)
  data.frame(state = clean_st(paste(w[seq_len(k)], collapse = " ")), pop = suppressWarnings(as.numeric(w[length(w)])) * 1000)
})
pop_df <- do.call(rbind, pop_rows)
pm$pop2011 <- pop_df$pop[match(pm$state, pop_df$state)]
stopifnot(!anyNA(pm$pop2011))

pm$deflator <- pm$gsdp / exp(pm$size)
pm$real_inv_pc <- (pm$completed_rs_million * 1e6 / pm$deflator) / pm$pop2011
pm$log_real_inv_pc <- log1p(pm$real_inv_pc)
pm$gsdp_lag1 <- ave(pm$gsdp, pm$state, FUN = function(z) c(NA, z[-length(z)]))
pm$invest_lag_gsdp <- 100 * pm$completed_rs_million * 10 / pm$gsdp_lag1
pm$gsdp_trend <- ave(log(pm$gsdp), pm$state, FUN = function(z) exp(predict(lm(z ~ seq_along(z)))))
pm$invest_trend_gsdp <- 100 * pm$completed_rs_million * 10 / pm$gsdp_trend
pm$invest_ma2 <- ave(pm$invest, pm$state, FUN = function(z) c(NA, (z[-1] + z[-length(z)]) / 2))
pm$invest_ma3 <- ave(pm$invest, pm$state, FUN = function(z) {
  if (length(z) < 3) return(rep(NA, length(z)))
  c(NA, NA, (z[3:length(z)] + z[2:(length(z) - 1)] + z[1:(length(z) - 2)]) / 3)
})

d_den1 <- merge(pm[c("state", "year", "invest", "real_inv_pc", "log_real_inv_pc", "invest_lag_gsdp", "invest_trend_gsdp", "invest_ma2")],
                transform(pm[c("state", "year", xn)], year = year + 1), by = c("state", "year"))
d_den2 <- merge(pm[c("state", "year", "invest_ma2")],
                transform(pm[c("state", "year", xn)], year = year + 2), by = c("state", "year"))
d_den3 <- merge(pm[c("state", "year", "invest_ma3")],
                transform(pm[c("state", "year", xn)], year = year + 3), by = c("state", "year"))

res_den <- rbind(
  run_table("Baseline: completed / year-t GSDP", "invest", d_den1, xn),
  run_table("Denominator fix: completed / trend GSDP", "invest_trend_gsdp", d_den1, xn),
  run_table("Denominator fix: completed / lagged GSDP", "invest_lag_gsdp", d_den1, xn),
  run_table("Denominator fix: real Rs per person (level)", "real_inv_pc", d_den1, xn),
  run_table("Denominator fix: log(1 + real Rs per person)", "log_real_inv_pc", d_den1, xn),
  run_table("Smoothed CMIE: 2-yr avg invest (t-2 lag)", "invest_ma2", d_den2, xn),
  run_table("Smoothed CMIE: 3-yr avg invest (t-3 lag)", "invest_ma3", d_den3, xn)
)
write.csv(res_den, "results/exp_denominator_fix.csv", row.names = FALSE)

# --- 2. Extra policy variables (SOTR, T&D losses, BRAP, EFSI 2013, Highways/Rail) ---
w_ap <- unique(pm$ap_weight[!is.na(pm$ap_weight)])
merge_ap_wt <- function(col_name, target_df) {
  v <- sp[[col_name]][match(paste(target_df$state, target_df$year), paste(sp$state, sp$year))]
  tg <- sp[[col_name]][match(paste("Telangana", target_df$year), paste(sp$state, sp$year))]
  ifelse(target_df$state == "Andhra Pradesh" & !is.na(tg), w_ap * v + (1 - w_ap) * tg, v)
}
merge_ap_sum <- function(col_name, target_df) {
  v <- sp[[col_name]][match(paste(target_df$state, target_df$year), paste(sp$state, sp$year))]
  tg <- sp[[col_name]][match(paste("Telangana", target_df$year), paste(sp$state, sp$year))]
  ifelse(target_df$state == "Andhra Pradesh" & !is.na(tg), v + tg, v)
}
pm$sotr <- g$sotr[match(paste(pm$state, pm$year), paste(g$state, g$year))]
pm$td_loss <- merge_ap_wt("electricity_td_losses_pct", pm)
pm$brap_score <- merge_ap_wt("brap_eodb_score", pm)
pm$nh_dens <- log(100 * merge_ap_sum("national_highways_km", pm) / pm$area)
pm$rail_dens <- log(100 * merge_ap_sum("railway_route_km", pm) / pm$area)

ex_vars <- c(xn, "sotr", "td_loss", "brap_score", "nh_dens", "rail_dens")
d_ex <- merge(pm[c("state", "year", "invest")],
              transform(pm[c("state", "year", ex_vars)], year = year + 1), by = c("state", "year"))

# Mundlak with EFSI 2013
m_ef <- d_ex[complete.cases(d_ex[c("invest", xn, "sotr")]), ]
for (v in c(xn, "sotr")) {
  m_ef[[paste0(v, "_b")]] <- ave(m_ef[[v]], m_ef$state)
  m_ef[[paste0(v, "_w")]] <- m_ef[[v]] - m_ef[[paste0(v, "_b")]]
}
m_ef$efsi2013 <- eodb$efsi_2013_score[match(m_ef$state, eodb$state)]
br_mean <- tapply(pm$brap_score, pm$state, mean, na.rm = TRUE)
m_ef$brap_mean <- as.numeric(br_mean[m_ef$state])

res_ex <- rbind(
  run_table("CMIE 9 + SOTR (2005-2019)", "invest", d_ex, c(xn, "sotr")),
  run_table("CMIE 9 + T&D Losses (2005-2017)", "invest", d_ex[d_ex$year <= 2017, ], c(xn, "td_loss")),
  run_table("CMIE 9 + BRAP score alone (2016-2018)", "invest", d_ex, "brap_score"),
  run_table("CMIE 9 + BRAP score full (2016-2018)", "invest", d_ex, c(xn, "brap_score")),
  run_table("CMIE 9 + National Highways & Rail (no road)", "invest", d_ex, c(setdiff(xn, "road"), "nh_dens", "rail_dens")),
  run_table("Mundlak between + EFSI 2013 + avg BRAP", "invest", m_ef,
            c(paste0(c(xn, "sotr"), "_w"), paste0(c(xn, "sotr"), "_b"), "efsi2013", "brap_mean"), fe_str = "year")
)
write.csv(res_ex, "results/exp_extra_vars.csv", row.names = FALSE)

# --- 3. Multi-year lags & Public Capital Stock / Cumulative Capex ---
# Reconstruct constant-price GSDP chain index cleanly from growth:
g$real_idx <- 100
for (s in unique(g$state)) {
  idx <- which(g$state == s)
  for (i in 2:length(idx)) g$real_idx[idx[i]] <- g$real_idx[idx[i - 1]] * (1 + g$growth[idx[i]] / 100)
}
# Nominal deflator scaled to 2011 = 1 per state
g$def_idx <- g$gsdp / g$real_idx
for (s in unique(g$state)) {
  idx <- which(g$state == s)
  b11 <- g$def_idx[idx[g$year[idx] == 2011]]
  g$def_idx[idx] <- g$def_idx[idx] / b11
}
g$real_capex_cr <- (g$capex * g$gsdp / 10000) / g$def_idx
g$capstock <- NA
for (s in unique(g$state)) {
  idx <- which(g$state == s)
  I <- g$real_capex_cr[idx]
  K <- numeric(length(I)); K[1] <- I[1] / 0.12
  for (t in 2:length(I)) K[t] <- if (is.na(I[t])) NA else 0.95 * K[t - 1] + I[t]
  g$capstock[idx] <- log(K)
}
g$inv_cum3 <- ave(g$invest, g$state, FUN = function(z) {
  out <- rep(NA, length(z))
  for (i in seq_len(length(z) - 2)) out[i] <- z[i] + z[i + 1] + z[i + 2]
  out
})
g$fac_cum3 <- ave(g$factory, g$state, FUN = function(z) {
  out <- rep(NA, length(z))
  for (i in seq_len(length(z) - 2)) out[i] <- z[i] + z[i + 1] + z[i + 2]
  out
})

lag_list <- lapply(1:5, function(L) {
  dL <- merge(pm[c("state", "year", "invest")], transform(pm[c("state", "year", xn)], year = year + L), by = c("state", "year"))
  run_table(paste0("CMIE 9-var lag t-", L), "invest", dL, xn)
})
d_pim_c <- merge(g[g$year <= 2019, c("state", "year", "invest", "inv_cum3")],
                 transform(g[c("state", "year", core6, "capstock")], year = year + 1), by = c("state", "year"))
d_pim_f <- merge(g[c("state", "year", "factory", "fac_cum3")],
                 transform(g[c("state", "year", core6, "capstock")], year = year + 1), by = c("state", "year"))

res_lags <- rbind(
  do.call(rbind, lag_list),
  run_table("CMIE: log Public Capital Stock (Core 6)", "invest", d_pim_c, c("capstock", setdiff(core6, "capex"))),
  run_table("Factory (2005-2023): log Public Capital Stock (Core 6)", "factory", d_pim_f, c("capstock", setdiff(core6, "capex"))),
  run_table("CMIE cumulative 3-yr invest (t..t+2) on t-1 Core 6", "inv_cum3", d_pim_c, core6),
  run_table("Factory cumulative 3-yr invest (t..t+2) on t-1 Core 6", "fac_cum3", d_pim_f, core6),
  run_table("CMIE 9-var State FE only (no Year FE)", "invest", d_den1, xn, fe_str = "state")
)
write.csv(res_lags, "results/exp_lags_and_capex.csv", row.names = FALSE)

# --- 4. Unsupervised k-means (k=3), pooled interactions, and ML CV benchmarks ---
d_c <- d_den1[complete.cases(d_den1[c("invest", xn)]), ]
prof <- aggregate(d_c[xn], by = list(state = d_c$state), FUN = mean)
set.seed(42)
km <- kmeans(scale(as.matrix(prof[xn])), centers = 3, nstart = 50)
means_p <- tapply(prof$prod, km$cluster, mean)
cl_map <- setNames(match(km$cluster, order(means_p)), prof$state)
d_c$grp <- cl_map[d_c$state]

run_inter <- function(focal) {
  df <- d_c
  others <- setdiff(xn, focal)
  df$g1 <- df[[focal]] * (df$grp == 1)
  df$g2 <- df[[focal]] * (df$grp == 2)
  df$g3 <- df[[focal]] * (df$grp == 3)
  run_table(paste0("Pooled interaction: ", focal, " x Cluster"), "invest", df, c(others, "g1", "g2", "g3"))
}

# ML 5-fold CV RMSE on FE-demeaned CMIE residuals
set.seed(42)
Z <- demean(cbind(d_c$invest, as.matrix(d_c[xn])), data.frame(d_c$state, d_c$year))
dfZ <- as.data.frame(Z); names(dfZ) <- c("y", xn)
folds <- sample(rep(1:5, length.out = nrow(dfZ)))
cv_null <- cv_ols <- cv_rdg <- cv_tr <- cv_gm <- c()
for (k in 1:5) {
  tr <- dfZ[folds != k, ]; te <- dfZ[folds == k, ]
  cv_null <- c(cv_null, te$y^2)
  cv_ols  <- c(cv_ols,  (te$y - predict(lm(y ~ ., tr), te))^2)
  Xtr <- as.matrix(tr[xn]); sds <- apply(Xtr, 2, sd); Xtr_s <- scale(Xtr, center = FALSE, scale = sds)
  br <- drop(solve(crossprod(Xtr_s) + diag(100, ncol(Xtr_s)), crossprod(Xtr_s, tr$y))) / sds
  cv_rdg <- c(cv_rdg, (te$y - drop(as.matrix(te[xn]) %*% br))^2)
  cv_tr  <- c(cv_tr,  (te$y - predict(rpart(y ~ ., tr, control = rpart.control(maxdepth = 3, minbucket = 8)), te))^2)
  fg <- as.formula(paste("y ~", paste(paste0("s(", xn, ", k=4)"), collapse = " + ")))
  cv_gm  <- c(cv_gm,  (te$y - predict(gam(fg, data = tr, method = "REML"), te))^2)
}
ml_tbl <- data.frame(
  test = "ML 5-fold CV RMSE (within-FE CMIE)",
  variable = c("Null (predict 0)", "Ridge (lambda=100)", "Linear OLS", "GAM splines (REML)", "CART tree (rpart)"),
  n = nrow(dfZ), states = 19,
  coef = c(sqrt(mean(cv_null)), sqrt(mean(cv_rdg)), sqrt(mean(cv_ols)), sqrt(mean(cv_gm)), sqrt(mean(cv_tr))),
  se = NA, p_clustered = NA, p_wild = NA, effect = NA, within_r2 = NA, total_r2 = NA, rank = 1:5
)
res_cl <- rbind(run_inter("prod"), run_inter("credit"), run_inter("capex"), ml_tbl)
write.csv(res_cl, "results/exp_clusters_and_ml.csv", row.names = FALSE)

# --- 5. Medium- & Long-Run Overview (5-yr blocks, 14-yr differences, 19-state averages, linear trend FE) ---
g$era <- ifelse(g$year <= 2008, 1, ifelse(g$year <= 2013, 2, ifelse(g$year <= 2018, 3, 4)))
b_fac <- aggregate(g[c("factory", core6)], by = list(state = g$state, era = g$era), FUN = mean, na.rm = TRUE)
b_fac_l <- merge(b_fac[c("state", "era", "factory")],
                 transform(b_fac[c("state", "era", core6)], era = era + 1), by = c("state", "era"))
b_fac_l$year <- b_fac_l$era

gc <- g[g$year <= 2019, ]
gc$era_inv <- ifelse(gc$year >= 2005 & gc$year <= 2009, 1, ifelse(gc$year >= 2010 & gc$year <= 2014, 2, ifelse(gc$year >= 2015, 3, NA)))
mc_m <- merge(gc[!is.na(gc$era_inv), c("state", "year", "era_inv", "invest")],
              transform(gc[c("state", "year", core6)], year = year + 1), by = c("state", "year"))
b_cmie <- aggregate(mc_m[c("invest", core6)], by = list(state = mc_m$state, era = mc_m$era_inv), FUN = mean, na.rm = TRUE)
b_cmie$year <- b_cmie$era

# 14-year long difference (2018-22 minus 2004-08)
g$era_ld <- ifelse(g$year <= 2008, 1, ifelse(g$year >= 2018 & g$year <= 2022, 2, NA))
b_ld <- aggregate(g[!is.na(g$era_ld), c("factory", core6)],
                  by = list(state = g$state[!is.na(g$era_ld)], era = g$era_ld[!is.na(g$era_ld)]), FUN = mean)
ld_f <- b_ld[b_ld$era == 2, c("state", "factory", core6)]
e1_f <- b_ld[b_ld$era == 1, c("state", "factory", core6)]
stopifnot(identical(ld_f$state, e1_f$state))
for (v in c("factory", core6)) ld_f[[v]] <- ld_f[[v]] - e1_f[[v]]
m_ld <- lm(as.formula(paste("factory ~", paste(core6, collapse = " + "))), data = ld_f)
s_ld <- summary(m_ld)$coefficients
ld_tbl <- data.frame(
  test = "Factory 14-yr Long Difference (2018-22 minus 2004-08)",
  variable = core6, n = nrow(ld_f), states = 19,
  coef = s_ld[core6, 1], se = s_ld[core6, 2],
  p_clustered = s_ld[core6, 4], p_wild = s_ld[core6, 4],
  effect = s_ld[core6, 1] * apply(ld_f[core6], 2, sd),
  within_r2 = summary(m_ld)$r.squared, total_r2 = summary(m_ld)$adj.r.squared,
  rank = rank(-abs(s_ld[core6, 1] * apply(ld_f[core6], 2, sd)))
)

# 19-state pairwise correlations
g$td_loss <- merge_ap_wt("electricity_td_losses_pct", g)
st_c <- aggregate(g[g$year <= 2019, c("invest", core6, "sotr", "td_loss")], by = list(state = g$state[g$year <= 2019]), FUN = mean, na.rm = TRUE)
st_c$efsi <- eodb$efsi_2013_score[match(st_c$state, eodb$state)]
st_f <- aggregate(g[g$year <= 2022, c("factory", core6, "sotr", "td_loss")], by = list(state = g$state[g$year <= 2022]), FUN = mean, na.rm = TRUE)
st_f$efsi <- eodb$efsi_2013_score[match(st_f$state, eodb$state)]

cor_tbl <- function(label, df_s, out_col) {
  vs <- c(core6, "sotr", "td_loss", "efsi")
  cts <- lapply(vs, function(v) cor.test(df_s[[out_col]], df_s[[v]]))
  data.frame(
    test = label, variable = vs, n = nrow(df_s), states = 19,
    coef = sapply(cts, function(z) unname(z$estimate)), se = NA,
    p_clustered = sapply(cts, function(z) z$p.value),
    p_wild = sapply(cts, function(z) z$p.value),
    effect = sapply(cts, function(z) unname(z$estimate)),
    within_r2 = NA, total_r2 = NA,
    rank = rank(-abs(sapply(cts, function(z) unname(z$estimate))))
  )
}

# State FE + linear trend (keeping national macro cycles)
d1_all <- merge(g[c("state", "year", "invest", "factory")],
                transform(g[c("state", "year", core6)], year = year + 1), by = c("state", "year"))

res_med <- rbind(
  run_table("CMIE 5-yr Blocks (3 eras, State + Era FE)", "invest", b_cmie, core6),
  run_table("Factory 5-yr Blocks Lagged 1 Era (State + Era FE)", "factory", b_fac_l, core6),
  ld_tbl,
  cor_tbl("Cross-state pairwise corr: CMIE (2005-2019)", st_c, "invest"),
  cor_tbl("Cross-state pairwise corr: Factory (2005-2022)", st_f, "factory"),
  run_table("CMIE State FE + linear trend (Core 6)", "invest", d1_all[d1_all$year <= 2019, ], c(core6, "year"), fe_str = "state"),
  run_table("Factory State FE + linear trend (Core 6)", "factory", d1_all, c(core6, "year"), fe_str = "state")
)
write.csv(res_med, "results/exp_medium_long_run.csv", row.names = FALSE)
cat("07_robustness_and_extensions.R completed successfully.\n")
