"""Summary of the re-reading of the 100 flagged cases (R1, R2a, R3, R6, R7b), 30-31 December 2026.

Run from the repository root: python src/reread_summary.py
The final class is ket_qua_chot where it is filled in, otherwise ket_qua_doc_lai (the class as entered).
Writes results/07_rule_validation/reread_summary.csv: one row per rule and one for all cases.
"""
from math import sqrt
from pathlib import Path

import pandas as pd

D = Path("results/07_rule_validation")
t = pd.read_csv(D / "validation_samples/doc_lai_100_case.csv", encoding="utf-8-sig")
final = t["ket_qua_doc_lai"]
if "ket_qua_chot" in t:
    final = t["ket_qua_chot"].where(t["ket_qua_chot"].notna(), final)
flags = pd.read_csv(D / "tong_hop_luat.csv", encoding="utf-8-sig").set_index("luat")["bi_danh_dau"]
SCOPE, Z = 210_887, 1.959964
CLASSES = ["đúng", "báo nhầm do dữ liệu", "không xác định"]


def wilson(k, n):
    p, d = k / n, 1 + Z**2 / n
    h = Z * sqrt(p * (1 - p) / n + Z**2 / (4 * n**2))
    return (p + Z**2 / (2 * n) - h) / d, (p + Z**2 / (2 * n) + h) / d


rows = []
for rule in ["R1", "R2a", "R3", "R6", "R7b"]:
    m = t["luat"] == rule
    n_true, n_false, n_und = [int((final[m] == c).sum()) for c in CLASSES]
    lo, hi = wilson(n_true, int(m.sum()))
    rows.append([rule, int(m.sum()), int((t.loc[m, "ket_qua_doc_lai"] == t.loc[m, "ket_qua_lan_dau"]).sum()),
                 int((final[m] == t.loc[m, "ket_qua_lan_dau"]).sum()), n_true, n_false, n_und,
                 100 * lo, 100 * hi, 100 * hi * flags[rule] / SCOPE])
out = pd.DataFrame(rows, columns=["rule", "cases", "same_class_as_entered", "same_class_final", "true_signal", "false_alarm",
                                  "undetermined", "wilson_low_pct", "wilson_high_pct", "max_share_of_items_pct"])
assert (out[["true_signal", "false_alarm", "undetermined"]].sum(axis=1) == out["cases"]).all()
out.loc[len(out)] = ["all", out["cases"].sum(), out["same_class_as_entered"].sum(), out["same_class_final"].sum()] + [None] * 6
out.to_csv(D / "reread_summary.csv", index=False, encoding="utf-8-sig")
print(out.to_string(index=False))
