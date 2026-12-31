"""Traceability table: every number added after peer review, with the result file, row and column it comes from.

Run from the repository root after steps 20-22 and src/reread_summary.py: python src/number_trace.py
Each value is read again from the result file, rounded as in the paper and compared with the number as printed.
Writes docs/number_trace.csv and stops with an error if any number does not match.
"""
import csv
import sys
from pathlib import Path

import pandas as pd

R = Path("results")
PAIR, CANC = "20_pairing_audit/pairing_audit.csv", "20_pairing_audit/cancellation_counts.csv"
COX, RISK = "21_clustered_cox/cox_clustered.csv", "21_clustered_cox/at_risk_and_events_by_period.csv"
CLUS, SAMP = "21_clustered_cox/clusters.csv", "21_clustered_cox/sample_counts.csv"
RMST, LAND = "22_rmst_bootstrap/rmst_cluster_bootstrap.csv", "22_rmst_bootstrap/landmark_counts.csv"
OLD_HR = "15_payment_time/hr_mo_hinh_chinh.csv"
OLD_G8 = "18_sensitivity/hr_g8.csv"
OLD_RMST = "15_payment_time/so_sanh_moc_va_rmst.csv"
cache, rows = {}, []


def cell(file, where, col):
    if file not in cache:
        cache[file] = pd.read_csv(R / file, encoding="utf-8-sig")
        if file == CANC:
            cache[file].columns = ["quantity", "items"]
    t = cache[file]
    m = pd.Series(True, index=t.index)
    for k, v in where.items():
        m &= t[k] == v
    assert m.sum() == 1, (file, where, int(m.sum()))
    return t.index[m][0] + 2, t.loc[m, col].iloc[0]


def add(place, what, printed, file, where, col, digits=2):
    """printed: number as in the paper or letter; digits=None means a count."""
    line, v = cell(file, where, col)
    got = f"{int(v):,}" if digits is None else f"{v:.{digits}f}"
    ok = got.lstrip("-") == printed.lstrip("-") and (got.startswith("-") == printed.startswith("-"))
    rows.append([place, what, printed, f"results/{file}", line, "; ".join(f"{k} = {v}" for k, v in where.items()), col,
                 v, "yes" if ok else "NO"])


def hr(place, what, model, signal, printed, cl="vendor"):
    p, lo, hi = printed.split()
    w = {"model": model, "signal": signal}
    add(place, what + ", HR", p, COX, w, "HR")
    add(place, what + ", lower limit", lo, COX, w, cl + "_low")
    add(place, what + ", upper limit", hi, COX, w, cl + "_high")


def rm(place, what, name, printed, cl="vendor"):
    w = {"analysis": name}
    for p, c, t in zip(printed.split(), ["difference", cl + "_low", cl + "_high"], ["difference", "lower limit", "upper limit"]):
        add(place, f"{what}, {t} (days)", p, RMST, w, c, 1)


IS = " + invoice status"
P4, T4 = "Paper §4.3, Pitfall 4", "Paper Table 4"
# R3
hr(P4 + "; abstract; Table 4; letter R1C5", "R3 with invoice status", "main" + IS, "R3", "1.08 0.95 1.24")
hr(P4 + "; Table 4; letter R1C5", "R3, clock from first invoice receipt", "clock from invoice", "R3", "0.97 0.84 1.13")
hr(P4 + "; letter R1C5", "R3 with invoice status and vendor strata", "vendor-stratified" + IS, "R3", "1.14 1.04 1.26")
rm(P4 + "; Table 4; letter R1C3, R3C2", "R3, day-30 landmark", "R3, day-30 landmark", "-12.5 -19.5 -6.8")
rm(P4 + "; letter R1C5, R3C2", "R3, day-30 landmark, invoice by day 30", "R3, day-30 landmark, invoice received by day 30",
   "-3.6 -10.0 5.0")
for q, p, t in [("R3_flagged_by_day_30", "521", "R3 items flagged by day 30"),
                ("R3_first_flagged_after_day_30", "1,427", "comparison items first flagged after day 30"),
                ("not_flagged_by_day_30_with_invoice_by_day_30", "106,303", "other landmark items with an invoice by day 30 (521 not included)")]:
    add(P4 + "; letter R3C2", t, p, LAND, {"quantity": q}, "items", None)
add(P4 + "; letter R3C2", "other items in the landmark set", "189,142", RMST, {"analysis": "R3, day-30 landmark"}, "comparison", None)
# periods (paper and letter R1C4)
for i, (per, risk, ev, r3, a, b) in enumerate([
        ("0-60", "203,607", "52,642", "302", "1.23 0.91 1.68", "0.90 0.68 1.19"),
        ("60-90", "134,239", "47,943", "542", "1.32 1.02 1.72", "1.09 0.85 1.39"),
        ("90-120", "76,754", "38,891", "563", "1.49 1.15 1.91", "1.14 0.93 1.40"),
        (">120", "32,293", "24,143", "441", "1.76 1.27 2.44", "1.18 0.87 1.60")], 1):
    w = {"period": per, "signal": "R3"}
    add(P4 + "; letter R1C4", f"days {per}, items at risk at start", risk, RISK, w, "at_risk_at_start", None)
    add("Letter R1C4", f"days {per}, all payments", ev, RISK, w, "all_events", None)
    add("Letter R1C4", f"days {per}, R3 payments", r3, RISK, w, "flagged_events", None)
    hr("Letter R1C4", f"R3, days {per}, main", "by period", f"R3_p{i}", a)
    hr(P4 + " (HR); letter R1C4, R2C4", f"R3, days {per}, with invoice status", "by period" + IS, f"R3_p{i}", b)
# Table 4
SG = [("R2a", "R2a"), ("R3", "R3"), ("lam_lai", "Rework"), ("R6", "R6"), ("R7b", "R7b")]
for col, model, vals in [
        ("HR main model", "main", ["1.28 0.83 1.97", "1.44 1.22 1.69", "4.84 3.29 7.12", "0.52 0.31 0.89", "4.60 2.47 8.58"]),
        ("HR invoice status added", "main" + IS, ["0.89 0.62 1.29", "1.08 0.95 1.24", "4.13 2.86 5.97", "0.60 0.39 0.92", "4.11 2.41 7.01"]),
        ("HR vendor-stratified", "vendor-stratified", ["2.00 1.45 2.77", "1.29 1.15 1.43", "5.25 3.96 6.95", "1.15 0.93 1.43", "3.77 2.94 4.83"])]:
    for (s, n), v in zip(SG, vals):
        hr(T4, f"{n}, {col}", model, s, v)
for s, n, model, v in [("R2a", "R2a", "creation-time covariates", "1.03 0.78 1.36"), ("R3", "R3", "clock from invoice", "0.97 0.84 1.13"),
                       ("lam_lai", "Rework", "debit-memo status", "0.63 0.37 1.05"), ("R6", "R6", "without two R6 vendors", "0.48 0.24 0.93"),
                       ("R7b", "R7b", "common origin", "1.42 0.60 3.32")]:
    hr(T4, f"{n}, HR key sensitivity", model, s, v)
for n, name, v in [("R2a", "R2a, day-30 landmark", "2.5 -25.8 17.7"), ("R3", "R3, day-30 landmark", "-12.5 -19.5 -6.8"),
                   ("Rework", "lam_lai, day-30 landmark", "-29.3 -37.0 -19.3"), ("R6", "R6, all items", "21.2 4.6 35.4"),
                   ("R7b", "R7b, all items", "-47.4 -55.9 -26.0")]:
    rm(T4, f"{n}, ΔRMST", name, v)
for n, p in [("R2a", "271"), ("R3", "521"), ("lam_lai", "262")]:
    add(T4 + ", note b", f"{n} items flagged by day 30", p, RMST, {"analysis": f"{n}, day-30 landmark"}, "flagged", None)
hr(T4 + ", note g", "R7b, common origin without vendorID_0550", "common origin without vendorID_0550", "R7b", "0.81 0.48 1.37")
rm(T4 + ", note g", "R7b, common origin without vendorID_0550, ΔRMST", "R7b, common origin without vendorID_0550", "-6.5 -18.9 5.0")
# other numbers
hr("Paper §3.5; letter R1C4", "R6 as time-varying", "R6 time-varying", "R6", "0.58 0.33 1.02")
hr("Paper §3.5; letter R1C4", "R6 as time-varying, vendor-stratified", "R6 time-varying, vendor-stratified", "R6", "1.33 1.06 1.65")
hr("Paper §4.3, Pitfall 1", "Rework, covariates known at creation only", "creation-time covariates", "lam_lai", "1.48 1.14 1.92")
hr("Paper §4.3, Pitfall 2", "R7b, common origin without vendorID_0550, with invoice status", "common origin without vendorID_0550" + IS, "R7b",
   "1.93 1.52 2.44")
for d, p in [(60, "54"), (30, "51"), (1440, "205")]:
    add("Paper §3.2", f"ambiguous items, Δ = {d} min", p, PAIR, {"delta_min": d}, "ambiguous_items", None)
O = "Paper §3.5; letter R1C3"
for q, p, t, pl in [("deleted_without_invoice_receipt", "7,265", "deleted items without an invoice receipt", "Paper §3.5; letter R1C4, R2C7"),
                    ("deleted_items", "7,280", "deleted items", "Paper §3.2, §3.5"), ("deleted_with_R3_signal", "0", "deleted items with an R3 signal", "Letter R1C4, R2C7"),
                    ("deleted_with_R2a_signal", "4", "deleted items with an R2a signal", "Letter R2C7"),
                    ("deleted_with_R6_signal", "2", "deleted items with an R6 signal", "Letter R2C7")]:
    add(pl, t, p, SAMP, {"quantity": q}, "items", None)
for s, c, p, t in [("analysis set", "purchase_orders", "56,505", "purchase orders, analysis set"), ("analysis set", "vendors", "1,272", "vendors, analysis set"),
                   ("R3", "purchase_orders", "1,455", "purchase orders with an R3 item"), ("R3", "vendors", "315", "vendors with an R3 item")]:
    add(O, t, p, CLUS, {"set": s}, c, None)
add("Paper §3.1; letter R1C3", "purchase orders in scope", "58,074", CLUS, {"set": "scope"}, "purchase_orders", None)
for sp, v, pl in [("Packaging", "-3.9", P4 + "; letter R1C5"), ("Additives", "-3.6", "Letter R1C5"), ("Sales", "0.4", "Letter R1C5"),
                  ("Latex & Monomers", "4.2", P4 + "; letter R1C5")]:
    add(pl, f"R3, landmark 14 days after invoice, {sp} (days)", v, RMST, {"analysis": f"R3, landmark 14 days after invoice, {sp}"}, "difference", 1)
# letter tables
L1 = "Letter R1C1"
for d, rc, am, ch, co in [(30, "2,073", "51", "21", "163,640"), (60, "2,116", "54", "0", "163,619"), (120, "2,171", "63", "14", "163,605"),
                          (1440, "2,397", "205", "53", "163,566")]:
    for c, p in [("paired_clears", rc), ("ambiguous_items", am), ("items_with_status_changed_vs_60", ch), ("completed", co)]:
        add(L1, f"Δ = {d} min, {c}", p, PAIR, {"delta_min": d}, c, None)
for q, p, pl in [("items_with_invoice_cancellation", "5,500", L1), ("items_with_2plus_cancellations", "307", L1),
                 ("items_with_cancellation_but_no_cancelled_event", "1,026", "Paper §3.2; letter R1C1")]:
    add(pl, q.replace("_", " "), p, CANC, {"quantity": q}, "items", None)
hr(L1 + ", R2C5", "R3 with Δ = 1 day, main (only HR in the letter)", "delta_1_day", "R3", "1.44 1.23 1.70")
hr(L1 + ", R2C5", "R3 with Δ = 1 day, with invoice status (only HR in the letter)", "delta_1_day" + IS, "R3", "1.09 0.95 1.24")
L3 = "Letter R1C3"
for f, w, p in [(OLD_HR, {"mo_hinh": "chinh", "bien": "R3"}, "1.37 1.51"), (OLD_G8, {"mo_hinh": "phan_tang_ncc", "bien": "R3"}, "1.22 1.35")]:
    for v, c in zip(p.split(), ["KTC_duoi", "KTC_tren"]):
        add(L3, f"R3, submitted interval, {w['mo_hinh']}, {c}", v, f, w, c)
hr(L3 + ", R3C2", "R3 main, clustered by purchase order", "main", "R3", "1.44 1.33 1.56", "po")
hr(L3, "R3 vendor-stratified, clustered by purchase order", "vendor-stratified", "R3", "1.29 1.19 1.38", "po")
rm(L3 + ", R3C2", "R3, day-30 landmark, clustered by purchase order", "R3, day-30 landmark", "-12.5 -17.2 -7.5", "po")
hr("Letter R1C4", "R3, covariates known at creation only", "creation-time covariates", "R3", "1.38 1.16 1.64")
hr("Letter R1C4", "R3, covariates known at creation only, with invoice status", "creation-time covariates" + IS, "R3", "0.96 0.82 1.13")
for m, t in [("deleted_censored", "deleted items censored at deletion"), ("deleted_subdistribution", "deletion as competing event")]:
    add("Letter R1C4, R2C7", f"R3, {t}, HR", "1.44", COX, {"model": m, "signal": "R3"}, "HR")
    add("Letter R1C4, R2C7", f"R3, {t}, with invoice status, HR", "1.08", COX, {"model": m + IS, "signal": "R3"}, "HR")
add("Letter R2C5", "R3, items without cancellations, HR", "1.47", COX, {"model": "no_cancellations", "signal": "R3"}, "HR")
add("Letter R2C5", "R3, items without cancellations, with invoice status, HR", "1.11", COX, {"model": "no_cancellations" + IS, "signal": "R3"}, "HR")

# re-reading of the 100 flagged cases (reread_summary.csv is computed from doc_lai_100_case.csv by src/reread_summary.py)
RR, PR = "07_rule_validation/reread_summary.csv", "Paper §4.2; letter R2C2; README"
add(PR, "re-reading, cases with the same class as entered (of 100)", "94", RR, {"rule": "all"}, "same_class_as_entered", None)
add(PR, "re-reading, cases with the same final class (of 100)", "98", RR, {"rule": "all"}, "same_class_final", None)
add(PR, "re-reading, cases read again", "100", RR, {"rule": "all"}, "cases", None)
for r, ps in [("R1", "4 16 0"), ("R2a", "18 2 0")]:
    for p, c in zip(ps.split(), ["true_signal", "false_alarm", "undetermined"]):
        add(PR, f"re-reading, final, {r}, {c.replace('_', ' ')}", p, RR, {"rule": r}, c, None)
add("Paper §4.2", "re-reading, final, R1, highest share of items (%)", "0.13", RR, {"rule": "R1"}, "max_share_of_items_pct")

Path("docs").mkdir(exist_ok=True)
with open("docs/number_trace.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["place", "quantity", "printed", "result_file", "line_in_file", "row", "column", "value_in_file", "match"])
    w.writerows(rows)
bad = [r for r in rows if r[-1] == "NO"]
print(f"{len(rows)} numbers checked, {len(bad)} do not match")
sys.exit("\n".join(map(str, bad)) if bad else 0)
