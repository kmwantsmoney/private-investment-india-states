# Refined consistent low-collinearity models ("Core 6"):
#   capex, deficit, credit, growth, power, prod
# Drops:
#   - road (RBI Table 146): stops in 2019-20, 14 single-year jumps > 30%, between r = -0.72 with prod
#   - wage (RBI Table 124): shares workers denominator with prod, between r = +0.83 (VIF(prod) = 16.1)
#   - size (log real GSDP): shares GSDP denominator with outcome (% GSDP), raw r = +0.71 with credit
#   - sotr (RBI Table 168): tested as sensitivity check (Core 6 + SOTR); within p > 0.50, between r = +0.60 with power
# Run from the project folder after 03_models.R.
suppressMessages({library(readxl); library(fixest)})
suppressWarnings(invisible(capture.output(source("code/03_models.R"))))  # gives p, x, wild()

rbi <- "data/rbi"
dir <- file.path(Sys.getenv("USERPROFILE", Sys.getenv("HOME")), "cmie_data")
places <- unique(p$state)
known <- c(places, "Telangana")
main19 <- sort(unique(p$state[p$main19]))

clean <- function(z) {
  z <- gsub("&", "and", z)
  z <- trimws(gsub(" +", " ", gsub("[^A-Za-z ]", "", z)))
  z <- sub("^NCT (of )?", "", z)
  z[z == "Chattisgarh"] <- "Chhattisgarh"
  z
}
num <- function(z) suppressWarnings(as.numeric(z))
is_year <- function(z) grepl("^(19|20)[0-9]{2}(\\.0)?(-[0-9]{2})?( *\\(.*\\))?$", trimws(z))
yr <- function(z) as.integer(substr(trimws(z), 1, 4))

read_rbi <- function(n) {
  f <- list.files(rbi, paste0("^", n, "T_.*XLSX$"), full.names = TRUE)
  f <- f[!grepl("\\(1\\)", f)]
  stopifnot(length(f) == 1)
  out <- list()
  for (s in excel_sheets(f)) {
    dd <- as.matrix(suppressMessages(read_excel(f, s, col_names = FALSE, col_types = "text")))
    head <- NULL
    for (i in seq_len(nrow(dd))) {
      r <- unname(dd[i, !is.na(dd[i, ])])
      if (length(r) < 2) next
      rest <- r[-1]
      if (sum(is_year(r)) >= 4 && all(is_year(r[-seq_len(length(r) - sum(is_year(r)))]))) {
        head <- yr(r[is_year(r)]); across <- "year"
      } else if (sum(clean(r) %in% known) >= 3) {
        head <- clean(rest); across <- "state"
      } else if (!is.null(head) && length(rest) == length(head)) {
        if (across == "year" && clean(r[1]) %in% known)
          out[[length(out) + 1]] <- data.frame(state = clean(r[1]), year = head, v = num(rest))
        if (across == "state" && is_year(r[1]))
          out[[length(out) + 1]] <- data.frame(state = head, year = yr(r[1]), v = num(rest))
      }
    }
  }
  dd <- do.call(rbind, out)
  dd <- dd[dd$state %in% known, ]
  stopifnot(!anyDuplicated(dd[c("state", "year")]))
  dd
}

pdftotext <- Sys.which("pdftotext")
if (pdftotext == "") pdftotext <- "C:/Program Files/Git/mingw64/bin/pdftotext.exe"
hb <- list.files(rbi, "^HSIS.*pdf$", full.names = TRUE)
page <- function(pg) system2(pdftotext, c("-raw", "-f", pg, "-l", pg, shQuote(hb), "-"), stdout = TRUE)
read_pdf <- function(pages) {
  out <- list()
  for (pg in pages) {
    t <- page(pg)
    h <- grep("^((19|20)[0-9]{2}(-[0-9]{2})? ?){4,}$", trimws(t), value = TRUE)[1]
    h <- yr(strsplit(trimws(h), " +")[[1]])
    for (line in t) {
      w <- strsplit(trimws(line), " +")[[1]]
      k <- length(w) - length(h)
      if (k < 1) next
      s <- clean(paste(w[seq_len(k)], collapse = " "))
      if (s %in% known)
        out[[length(out) + 1]] <- data.frame(state = s, year = h, v = num(gsub("\\*", "", w[-seq_len(k)])))
    }
  }
  dd <- do.call(rbind, out)
  stopifnot(!anyDuplicated(dd[c("state", "year")]))
  dd
}

# Build consistent 19-state x 20-year panel (2004-05 to 2023-24)
grid <- expand.grid(state = main19, year = 2003:2023, stringsAsFactors = FALSE)
look <- function(dd, s, y) dd$v[match(paste(s, y), paste(dd$state, dd$year))]
total <- function(dd, s, y) {
  v <- look(dd, s, y)
  tg <- look(dd, rep("Telangana", length(s)), y)
  ifelse(s == "Andhra Pradesh" & !is.na(tg), v + tg, v)
}
col <- function(dd, shift = 0) total(dd, grid$state, grid$year + shift)

cur_old <- read_pdf(50:51); con_old <- read_pdf(55:56); con_99 <- read_pdf(54)
pc_old <- read_pdf(40:41); nsdp_old <- read_pdf(60:61)
cur_new <- read_rbi(21); con_new <- read_rbi(22)
link <- function(new, old) total(new, grid$state, rep(2011, nrow(grid))) / total(old, grid$state, rep(2011, nrow(grid)))

grid$gsdp <- ifelse(grid$year < 2011, col(cur_old) * link(cur_new, cur_old), col(cur_new))
real <- ifelse(grid$year < 2011, col(con_old) * link(con_new, con_old), col(con_new))
prev <- real[match(paste(grid$state, grid$year - 1), paste(grid$state, grid$year))]
grid$growth <- 100 * (real / prev - 1)
g04 <- 100 * (col(con_99) / col(con_99, -1) - 1)
grid$growth[grid$year == 2004] <- g04[grid$year == 2004]

pct <- function(crore) 100 * crore * 100 / grid$gsdp
grid$capex <- pct(col(read_rbi(174)))
grid$deficit <- pct(col(read_rbi(164)))
grid$sotr <- pct(col(read_rbi(168)))
grid$credit <- pct(col(read_rbi(156), 1))

persons <- col(read_rbi(123))
grid$wage <- log(col(read_rbi(124)) * 1e5 / persons)
grid$prod <- log(col(read_rbi(127)) * 1e5 / persons)
grid$size <- log(real)
grid$factory <- 100 * col(read_rbi(130)) / grid$gsdp

pop <- function(s) look(nsdp_old, s, 2014) * 1e5 / look(pc_old, s, 2014)
people <- c(pop("Andhra Pradesh"), pop("Telangana"))
w_ap <- people[1] / sum(people)
power <- read_rbi(138)
ap <- look(power, grid$state, grid$year)
tg <- look(power, rep("Telangana", nrow(grid)), grid$year)
split <- grid$state == "Andhra Pradesh" & !is.na(tg)
grid$power <- log(ifelse(split, w_ap * ap + (1 - w_ap) * tg, ap))

pm <- p[p$main19, ]
grid$invest <- pm$invest[match(paste(grid$state, grid$year), paste(pm$state, pm$year))]
grid <- grid[grid$year >= 2004, ]
grid <- grid[order(grid$state, grid$year), ]
grid$invest_ma2 <- ave(grid$invest, grid$state, FUN = function(z) c(NA, (z[-1] + z[-length(z)]) / 2))
write.csv(grid, file.path(dir, "panel_refined.csv"), row.names = FALSE)

# Labels and core specification
labels <- c(
  capex = "Government capital outlay (% GSDP)",
  deficit = "Gross fiscal deficit (% GSDP)",
  credit = "Bank credit (% GSDP)",
  growth = "Real GSDP growth (%)",
  power = "Power per person (log)",
  prod = "Factory value added per person (log)",
  sotr = "State own tax revenue (% GSDP)"
)
core6 <- c("capex", "deficit", "credit", "growth", "power", "prod")
core7 <- c(core6, "sotr")

# 1. Collinearity audit (VIFs & max correlations)
vif_table <- function(spec_name, vars, data) {
  df <- data[complete.cases(data[vars]), ]
  Z <- demean(as.matrix(df[vars]), data.frame(df$state, df$year))
  B <- aggregate(df[vars], by = list(state = df$state), FUN = mean)[vars]
  Cw <- cor(Z); Cb <- cor(B)
  data.frame(
    spec = spec_name, variable = vars,
    vif_within = round(diag(solve(Cw)), 3),
    vif_between = round(diag(solve(Cb)), 3),
    max_r_within = round(max(abs(Cw[upper.tri(Cw)])), 3),
    max_r_between = round(max(abs(Cb[upper.tri(Cb)])), 3)
  )
}
vifs <- rbind(
  vif_table("Core 6 (2004-2022)", core6, grid[grid$year <= 2022, ]),
  vif_table("Core 6 + SOTR (2004-2022)", core7, grid[grid$year <= 2022, ])
)
stopifnot(all(vifs$vif_within[vifs$spec == "Core 6 (2004-2022)"] < 1.5),
          all(vifs$vif_between[vifs$spec == "Core 6 (2004-2022)"] < 3.0))
write.csv(vifs, "results/refined_vif.csv", row.names = FALSE)

# 2. Estimation helpers
run_mod <- function(name, outcome, data, vars, fe_str = "state + year") {
  df <- data[complete.cases(data[c(outcome, vars)]), ]
  f <- as.formula(paste(outcome, "~", paste(vars, collapse = " + "), "|", fe_str))
  m <- feols(f, df, cluster = ~state)
  fe_df <- if (fe_str == "year") data.frame(df$year) else data.frame(df$state, df$year)
  w <- wild(df[[outcome]], as.matrix(df[vars]), df$state, df$year, fe = fe_df)
  r <- data.frame(
    model = name, variable = vars, cause = unname(labels[vars]),
    n = nobs(m), states = length(unique(df$state)),
    coef = coef(m)[vars], se = se(m)[vars],
    p_clustered = pvalue(m)[vars], p_wild = w$table[, 3],
    effect = coef(m)[vars] * w$sdx,
    effect_sd = coef(m)[vars] * w$sdx / w$sdy,
    within_r2 = r2(m, "wr2"), total_r2 = r2(m, "r2")
  )
  r <- r[order(-abs(r$effect)), ]
  r$rank <- seq_len(nrow(r))
  r
}

lag1 <- transform(grid[c("state", "year", core7, "wage", "size")], year = year + 1)
lag2 <- transform(grid[c("state", "year", core7)], year = year + 2)
d1 <- merge(grid[c("state", "year", "invest", "invest_ma2", "factory")], lag1, by = c("state", "year"))
d2 <- merge(grid[c("state", "year", "invest", "invest_ma2", "factory")], lag2, by = c("state", "year"))

# Cap extreme values helper
cap_q <- function(df, col, q) { df[[col]] <- pmin(df[[col]], quantile(df[[col]], q, na.rm = TRUE)); df }

# Mundlak wrapper
run_mundlak <- function(name, outcome, data, vars) {
  df <- data[complete.cases(data[c(outcome, vars)]), ]
  for (v in vars) {
    df[[paste0(v, "_b")]] <- ave(df[[v]], df$state)
    df[[paste0(v, "_w")]] <- df[[v]] - df[[paste0(v, "_b")]]
  }
  wv <- paste0(vars, "_w"); bv <- paste0(vars, "_b")
  allm <- c(wv, bv)
  f <- as.formula(paste(outcome, "~", paste(allm, collapse = " + "), "| year"))
  m <- feols(f, df, cluster = ~state)
  w <- wild(df[[outcome]], as.matrix(df[allm]), df$state, df$year, fe = data.frame(df$year))
  data.frame(
    model = name,
    part = rep(c("within", "between"), each = length(vars)),
    variable = vars, cause = unname(labels[vars]),
    n = nobs(m), states = length(unique(df$state)),
    coef = coef(m)[allm], se = se(m)[allm],
    p_clustered = pvalue(m)[allm], p_wild = w$table[, 3],
    effect = coef(m)[allm] * w$sdx,
    within_r2 = r2(m, "wr2"), total_r2 = r2(m, "r2")
  )
}

res <- rbind(
  # Primary consistent extended Factory GFCF (2005-2023) & balanced (2005-2022)
  run_mod("Factory GFCF (2005-2023, t-1): Core 6", "factory", d1, core6),
  run_mod("Factory GFCF (2005-2022 balanced, t-1): Core 6", "factory", d1[d1$year <= 2022, ], core6),
  run_mod("Factory GFCF (2005-2023 excl COVID 2020): Core 6", "factory", d1[d1$year != 2020, ], core6),
  run_mod("Factory GFCF (2005-2023, t-1): Core 6 + SOTR", "factory", d1, core7),
  run_mod("Factory GFCF (2005-2023, t-2): Core 6", "factory", d2, core6),
  run_mod("Factory GFCF (2005-2023, capped 95th pct): Core 6", "factory", cap_q(d1, "factory", 0.95), core6),
  # Broad private investment (CMIE 2005-2019)
  run_mod("CMIE invest (2005-2019, t-1): Core 6", "invest", d1[d1$year <= 2019, ], core6),
  run_mod("CMIE invest (2005-2019, t-1): Core 6 + SOTR", "invest", d1[d1$year <= 2019, ], core7),
  run_mod("CMIE 2-yr smoothed (t-2): Core 6", "invest_ma2", d2[d2$year <= 2019, ], core6),
  run_mod("CMIE invest (2005-2019, capped 95th pct): Core 6", "invest", cap_q(d1[d1$year <= 2019, ], "invest", 0.95), core6)
)
write.csv(res, "results/refined_results.csv", row.names = FALSE)

# 3. Mundlak within/between on Core 6 (balanced 2005-2022 Factory & 2005-2019 CMIE)
mund <- rbind(
  run_mundlak("Mundlak Factory GFCF (2005-2022 balanced)", "factory", d1[d1$year <= 2022, ], core6),
  run_mundlak("Mundlak CMIE invest (2005-2019 balanced)", "invest", d1[d1$year <= 2019, ], core6)
)
# Self-check: balanced Mundlak within == two-way FE coefs
fe_fac_bal <- res[res$model == "Factory GFCF (2005-2022 balanced, t-1): Core 6", ]
mw_fac <- mund[mund$model == "Mundlak Factory GFCF (2005-2022 balanced)" & mund$part == "within", ]
stopifnot(isTRUE(all.equal(unname(mw_fac$coef), unname(fe_fac_bal$coef[match(core6, fe_fac_bal$variable)]), tolerance = 1e-6)))
write.csv(mund, "results/refined_mundlak.csv", row.names = FALSE)

# 4. Leave-one-state-out stability across all 19 states
loo <- rbind(
  do.call(rbind, lapply(main19, function(s) {
    r <- run_mod(paste("Factory LOO without", s), "factory", d1[d1$state != s, ], core6)
    r[r$variable == "prod", ]
  })),
  do.call(rbind, lapply(main19, function(s) {
    r <- run_mod(paste("CMIE LOO without", s), "invest", d1[d1$year <= 2019 & d1$state != s, ], core6)
    r[r$variable == "prod", ]
  }))
)
write.csv(loo, "results/refined_loo.csv", row.names = FALSE)

# 5. Out-of-sample 5-fold CV RMSE on FE-demeaned outcome: Core 6 vs Old 9-var baseline (Factory & CMIE)
cv_compare <- function(outcome, data, vars_new, vars_old) {
  df <- data[complete.cases(data[c(outcome, vars_new, vars_old)]), ]
  set.seed(42)
  folds <- sample(rep(1:5, length.out = nrow(df)))
  eval_vars <- function(v) {
    Z <- demean(cbind(df[[outcome]], as.matrix(df[v])), data.frame(df$state, df$year))
    dz <- as.data.frame(Z); names(dz) <- c("y", v)
    err <- unlist(lapply(1:5, function(k) {
      tr <- dz[folds != k, ]; te <- dz[folds == k, ]
      (te$y - predict(lm(y ~ ., tr), te))^2
    }))
    sqrt(mean(err))
  }
  Z0 <- demean(df[[outcome]], data.frame(df$state, df$year))
  c(null = sqrt(mean(Z0^2)), core6 = eval_vars(vars_new), old_vars = eval_vars(vars_old))
}

# Print concise summary report to stdout
cat("\n================ REFINED VIF AUDIT ================\n")
print(vifs, row.names = FALSE)

for (mname in unique(res$model)) {
  r <- res[res$model == mname, ]
  cat(sprintf("\n== %s | n=%d | within R2=%.4f | total R2=%.4f\n",
      mname, r$n[1], r$within_r2[1], r$total_r2[1]))
  print(data.frame(rank = r$rank, var = r$variable, coef = signif(r$coef, 3),
    effect = round(r$effect, 3), p_clust = round(r$p_clustered, 3), p_wild = round(r$p_wild, 3),
    sig = ifelse(r$p_wild < 0.05, "**", ifelse(r$p_wild < 0.10, "*", ""))), row.names = FALSE)
}

for (mn in unique(mund$model)) {
  cat("\n==", mn, "\n")
  r <- mund[mund$model == mn, ]
  print(data.frame(part = r$part, var = r$variable, coef = signif(r$coef, 3),
    effect = round(r$effect, 3), p_clust = round(r$p_clustered, 3), p_wild = round(r$p_wild, 3),
    sig = ifelse(r$p_wild < 0.05, "**", ifelse(r$p_wild < 0.10, "*", ""))), row.names = FALSE)
}

cat("\n================ LOO STABILITY OF PROD ================\n")
lf <- loo[grepl("^Factory", loo$model), ]; lc <- loo[grepl("^CMIE", loo$model), ]
cat(sprintf("Factory GFCF (2005-2023): coef %.3f to %.3f | p_wild %.4f to %.4f | <0.05 in %d / 19 runs\n",
    min(lf$coef), max(lf$coef), min(lf$p_wild), max(lf$p_wild), sum(lf$p_wild < 0.05)))
cat(sprintf("CMIE invest  (2005-2019): coef %.3f to %.3f | p_wild %.4f to %.4f | <0.05 in %d / 19 runs\n",
    min(lc$coef), max(lc$coef), min(lc$p_wild), max(lc$p_wild), sum(lc$p_wild < 0.05)))

cat("\n================ 5-FOLD WITHIN-FE CV RMSE ================\n")
cat("CMIE (2005-2019):   ", round(cv_compare("invest", merge(p[p$main19, c("state","year","invest")],
    transform(p[p$main19, c("state","year",names(x))], year=year+1), by=c("state","year")), core6, names(x)), 4), "\n")
cat("Factory (2005-2023):", round(cv_compare("factory", d1, core6, setdiff(names(x), "road")), 4), "\n")
