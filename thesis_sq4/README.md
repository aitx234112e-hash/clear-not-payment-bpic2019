# Thesis only: early warning (SQ4)

This folder holds the code and results of SQ4 of the bachelor thesis (early warning of control-deviation signals from trace prefixes, thesis Sections 3.7.4 and 4.4). The paper does not use SQ4, so this folder was added after the paper's release `v1.0-submission-r1`; that release is unchanged.

## Files

| Step | Command (from the repository root) | What it does | Thesis |
|---:|---|---|---|
| 20 | `python thesis_sq4/sq4_mo_ta.py <log> --ra thesis_sq4/results/ket_qua_sq4_mo_ta` | Descriptive part before any model is trained: signals within 90 and 120 days; train/test sizes and label-1 counts by prefix length, by rule and by creation month | §3.7.4, §4.4.1; Tables 3.10, 4.24–4.27 |
| 21 | `python thesis_sq4/sq4_mo_hinh.py <log> --chi-chinh --ra thesis_sq4/results/ket_qua_sq4_mo_hinh_boot_don` | Main and R3-only labels, prefixes 2–5: Logistic Regression, XGBoost and two simple baselines; bootstrap by purchase order; SHAP | §4.4.2–4.4.4; Tables 4.28–4.32 |
| 21b | `python thesis_sq4/sq4_mo_hinh.py <log> --ra <folder>` | All 9 configurations (main, R3 and 7 sensitivity analyses) × 4 prefix lengths | §4.4.5; Table 4.33 |
| 22 | `python thesis_sq4/sq4_phan_tich_sau.py thesis_sq4/results/ket_qua_sq4_mo_hinh_boot_don --log <log>` | Post-hoc analyses (run after seeing the results): Holm correction, prefix 5 without a payment clearing, cross-validation PR-AUC next to the test set | §4.4.6; Tables 4.34, 4.35 |

`sq4_mo_ta.py` and `sq4_mo_hinh.py` accept `--tu-kiem` ("self-test"), which runs unit tests on synthetic traces; both pass with the modules in `src/` of this repository. The scripts import the label, scope and status functions from `src/` (steps 3–7, 11 and 15), so the item and label counts match the rest of the thesis.

Extra libraries: scikit-learn, xgboost (shap is optional, only for beeswarm figures). Step 21b took several hours on the author's machine; XGBoost results depend on the number of CPU threads, so use the default (all threads).

## Results included

- `results/ket_qua_sq4_mo_ta/`: output of step 20.
- `results/ket_qua_sq4_mo_hinh_boot_don/`: output of steps 21 and 22 (metrics, paired comparisons, by month, by rule, SHAP, tuned parameters, post-hoc analyses). Per-item score files and SHAP arrays (larger than 2 MB) are not included.
- `results/ket_qua_sq4_mo_hinh_day_du_boot_don_tong_hop/`: all 9 configurations × 4 prefix lengths, merged from six runs (see the run log).
- `NHAT_KY_CHAY_SQ4.md`: run log with the date and command of every run, including one run that was discarded (limited CPU threads) and why.

The design (labels, split date, prefixes, models, baselines, metrics and reporting rules) was written in thesis Table 3.10 on 29/10/2026 and 05–06/11/2026, before the corresponding runs.
