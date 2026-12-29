# Step 21: Cox models (Efron ties) with robust standard errors clustered by vendor and by purchase order.
# Run from the repository root after: python src/reviewer_checks.py prepare
library(survival)
library(parallel)
out <- "results/21_clustered_cox"
sig <- c("R2a", "R3", "lam_lai", "R6", "R7b")
creation <- c(paste0("hm_", 1:7), "hm_khac", "log_gia_tri", "gia_tri_0", "log_quy_mo_ncc")
ctrl <- c("nhanh_b", "nhanh_khac", "nhieu_gr_ir", creation)
rd <- function(f) read.csv(file.path(out, "tmp", paste0(f, ".csv")))
row_of <- function(m, model, keep) {
  z <- summary(m)$coefficients
  data.frame(model = model, signal = keep, HR = exp(z[keep, 1]), vendor_low = exp(z[keep, 1] - 1.96 * z[keep, 4]),
             vendor_high = exp(z[keep, 1] + 1.96 * z[keep, 4]), se_robust = z[keep, 4], se_model = z[keep, 3])
}
fit <- function(d, model, extra = NULL, controls = ctrl, terms = sig, po = TRUE) {
  terms <- terms[sapply(terms, function(v) length(unique(d[[v]])) > 1)]
  f <- function(cl) as.formula(paste("Surv(start, stop, event) ~", paste(c(terms, controls, extra), collapse = " + "),
                                     "+ cluster(", cl, ")"))
  r <- row_of(coxph(f("vendor"), d), model, terms)
  r$po_low <- r$po_high <- NA
  if (po) { q <- row_of(coxph(f("po"), d), model, terms); r$po_low <- q$vendor_low; r$po_high <- q$vendor_high }
  r$model_low <- exp(log(r$HR) - 1.96 * r$se_model); r$model_high <- exp(log(r$HR) + 1.96 * r$se_model)
  r[, c("model", "signal", "HR", "vendor_low", "vendor_high", "po_low", "po_high", "model_low", "model_high")]
}
st <- "strata(stratum)"
jobs <- list(
  function() { d <- rd("main"); rbind(fit(d, "main"), fit(d, "main + invoice status", "ir"), fit(d, "vendor-stratified", st),
                                      fit(d, "vendor-stratified + invoice status", c("ir", st))) },
  function() { d <- rd("main"); rbind(fit(d, "creation-time covariates", controls = creation),
                                      fit(d, "creation-time covariates + invoice status", "ir", creation)) },
  function() {
    d <- survSplit(Surv(start, stop, event) ~ ., rd("main"), cut = c(60, 90, 120), episode = "ep")
    v <- c(); risk <- NULL
    for (l in sig) for (e in 1:4) { n <- paste0(l, "_p", e); d[[n]] <- d[[l]] * (d$ep == e); v <- c(v, n)
      k <- d$ep == e; f <- k & d[[l]] == 1
      risk <- rbind(risk, data.frame(period = c("0-60", "60-90", "90-120", ">120")[e], signal = l,
        flagged_items = length(unique(d$id[f])), flagged_events = sum(d$event[f]),
        at_risk_at_start = sum(d$start[k] == c(0, 60, 90, 120)[e]), all_events = sum(d$event[k]))) }
    write.csv(risk, file.path(out, "at_risk_and_events_by_period.csv"), row.names = FALSE)
    rbind(fit(d, "by period", terms = v, po = FALSE), fit(d, "by period + invoice status", "ir", terms = v, po = FALSE)) },
  function() { d <- rd("invoice_origin"); rbind(fit(d, "clock from invoice", "log_ir_day"),
                                                fit(d, "clock from invoice, vendor-stratified", c("log_ir_day", st))) },
  function() { d <- rd("r6_time_varying"); rbind(fit(d, "R6 time-varying"), fit(d, "R6 time-varying, vendor-stratified", st)) },
  function() { d <- rd("common_origin"); fit(d, "common origin") },
  function() { d <- rd("common_origin_without_0550"); rbind(fit(d, "common origin without vendorID_0550"),
                                                 fit(d, "common origin without vendorID_0550 + invoice status", "ir")) },
  function() { d <- rd("without_two_R6_vendors"); fit(d, "without two R6 vendors") },
  function() { d <- rd("debit_memo_status"); rbind(fit(d, "debit-memo status"), fit(d, "debit-memo status + invoice status", "ir")) })
for (n in c("no_cancellations", "delta_1_day", "deleted_censored", "deleted_subdistribution")) local({
  n <- n; jobs[[length(jobs) + 1]] <<- function() { d <- rd(n); rbind(fit(d, n, po = FALSE), fit(d, paste(n, "+ invoice status"), "ir", po = FALSE)) } })
res <- mclapply(jobs, function(j) j(), mc.cores = min(4, detectCores()), mc.preschedule = FALSE)
bad <- sapply(res, inherits, "try-error"); if (any(bad)) stop(paste(res[bad], collapse = "\n"))
write.csv(do.call(rbind, res), file.path(out, "cox_clustered.csv"), row.names = FALSE)
writeLines(capture.output(sessionInfo()), file.path(out, "sessionInfo.txt"))
