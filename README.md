# When a Clear Is Not a Payment

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25890647.svg)](https://doi.org/10.5281/zenodo.25890647)

The analyses cover the three research questions of the paper: conformance with a normative model (RQ1), rule validation by manual trace review (RQ2) and payment time (RQ3). Folder names are in English; script names, code comments and printed output are in Vietnamese, and the table below explains what each script does.

## Repository layout

| Folder / file | Content |
|---|---|
| `src/` | Analysis scripts, run in the order given below. `cau_hinh.py` holds the default log path. |
| `data/` | Place the event log here (not included). |
| `results/` | Output of each step, one folder per step (`NN_name`, where `NN` is the step number). |
| `cross_reading/` | Cross-reading of the manual trace review: 40 flagged cases classified three times, once with the help of a large language model, with the agreement scripts. |
| `thesis_sq4/` | Thesis only, not used in the paper: early-warning models (SQ4), added after release `v1.0-submission-r1`. See `thesis_sq4/README.md`. |
| `docs/` | Pseudocode of the pairing, status and tie rules (`clearing_and_status_rules.md`), and the table that links each number added after peer review to its result file (`number_trace.csv`). |
| `protocol/` | The rule acceptance criterion, as fixed on 18 October 2026 before the final samples were read, with the decision log. |
| `process_exploration.ipynb`, `payment_time.ipynb` | Notebooks that reproduce the RQ1 and RQ3 tables and figures. |
| `requirements.txt`, `requirements_used.txt` | Minimum library versions, and the exact versions used for the reported results (pip freeze). |

## Data

BPI Challenge 2019 event log: van Dongen, B.F. (2019), 4TU.ResearchData, https://doi.org/10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1. Download `BPI_Challenge_2019.xes` (about 700 MB) into `data/`, or set the environment variable `KLTN_LOG` to its path, or pass the path as the first argument of a script.

## Installation

```
pip install -r requirements.txt
Rscript -e 'install.packages("survival")'   # step 21 only
```

Python 3.12 was used, with pandas 3.0.6, PM4Py 2.7.23.8 and lifelines 0.30.3 (other versions in `requirements_used.txt`). Graphviz is optional (only for PNG process maps).

## Running

Run every command from the repository root, in this order; later steps reuse functions and outputs of earlier ones. Scripts that accept `--tu-kiem` ("self-test") first run unit tests on synthetic traces and stop if any test fails.

| Step | Command | What it does | Output | Paper |
|---:|---|---|---|---|
| 1 | `python src/kiem_tra_trang_thai_case.py` | Reads the log; activities; extraction time; edge cases | `results/01_case_status` | §3.1 |
| 2 | `python src/bang3_pheu_loc.py` | Scope filter (251,734 → 210,887 items) | `results/02_scope_filter` | §3.1 |
| 3 | `python src/r5_v2_phan_loai_clear.py --delta-phut 60` | Separates payment clearing from reversal clearing (Δ = 60 min) | `results/03_clear_classification` | §3.2 |
| 4 | `python src/g3_kiem_tra_bo_sung.py` | Choice of Δ; timestamp granularity | `results/04_delta_choice` | §3.2 |
| 5 | `python src/g4_kiem_tra.py` | R5 and debit memos, R4 merged into R5, time zone, rework indicator (uses `r4_thanh_phan.py`) | `results/05_r4_components`, `results/05_r5_debit_memo` | §3.2, §3.4 |
| 6 | `python src/g5_kiem_tra.py` | Line-item status: completed / open / deleted | `results/06_line_item_status` | §3.2 |
| 7 | `python src/kiem_chung_cuoi.py` | Rule set R1–R7b; final validation samples (seed 2026) and manual-reading file | `results/07_rule_validation` | §3.4, §4.2 |
| 8 | `python src/dem_su_kien_trang_thai.py` | Items and events by status | `results/08_event_counts` | §3.2 |
| 9 | `python src/sq1_kham_pha.py` | Activity frequencies, variants, branches, batch accounts; normative Petri net (`.pnml`) and its tests | `results/09_process_discovery` | §3.3, §4.1 |
| 10 | `python src/sq1_imf.py` | Inductive Miner – infrequent compared with the normative model | `results/10_inductive_miner` | §4.1 |
| 11 | `python src/sq2_tuan_thu.py` | Rule prevalence and concentration; alignments | `results/11_compliance` | §4.1, §4.2 |
| 12 | `python src/sq2_bo_sung.py` | Additional rule analyses (R6 groups; R1 on items without cancellations) | `results/12_compliance_extra` | §4.2 |
| 13 | `python src/kiem_chung_bo_sung.py` | Joins manual reading with rule output; R3 mechanism; alignments on all variants | `results/13_validation_join` | §3.4, §4.1, §4.2 |
| 14 | `jupyter notebook process_exploration.ipynb` | Reproduces the RQ1 tables and figures | `results/14_notebook_process` | §4.1 |
| 15 | `python src/sq3_thoi_gian.py` | Kaplan–Meier; Cox with time-varying covariates; day-30 landmark; Schoenfeld residuals; RMST | `results/15_payment_time` | §3.5, §4.3 |
| 16 | `python src/sq3_kiem_tra_co_che.py` | From signal to payment; rework and status definition | `results/15_payment_time` | §4.3 |
| 17 | `jupyter notebook payment_time.ipynb` | Reproduces steps 15–16 | `results/17_notebook_payment_time` | §4.3 |
| 18 | `python src/g8_kiem_tra.py` | Sensitivity analyses: vendor-stratified Cox, R6 without two vendors, R7b from a common time origin, covariates known at creation | `results/18_sensitivity` | §4.3, Fig. 3 |
| 19 | `python src/make_figure3.py` | Draws Fig. 3 (hazard ratios under four Cox models: main, main with invoice status, vendor-stratified, common time origin). Run it after step 21, whose output it reads | `results/19_figure3` | Fig. 3 |
| 20 | `python src/reviewer_checks.py prepare` | Added after peer review. Pairing audit: ambiguous pairs, relabelled clears, status changes and completed items for five values of Δ. Also writes the input files of steps 21–22 | `results/20_pairing_audit` | §3.2 |
| 21 | `Rscript src/reviewer_cox.R` | Added after peer review. Cox models with standard errors clustered by vendor and by purchase order: invoice status, clock from the first invoice receipt, effects by period for every signal, R6 as time-varying, R7b with invoice status, deleted items kept (censored, or as a competing event), Δ = 1 day | `results/21_clustered_cox` | §3.5, §4.3, Table 4 |
| 22 | `python src/reviewer_checks.py rmst` | Added after peer review. RMST differences with cluster-bootstrap intervals (500 replicates, seed 2026), including the comparison restricted to items with an invoice by day 30 and the four largest spend areas of R3 | `results/22_rmst_bootstrap` | §4.3, Table 4 |
| 23 | `python src/reread_summary.py`<br>`python src/number_trace.py` | Summarises the re-reading of the 100 flagged cases by rule. Checks every number added after peer review against the result files | `results/07_rule_validation/reread_summary.csv`<br>`docs/number_trace.csv` | all new numbers |

Step 2 also prints a status split based on a preliminary definition (completed 164,124); the status used in the paper is the final definition of step 6 (completed 163,619), counted in step 8. Steps 10–11 need PM4Py, step 13 also SciPy, and steps 15–18 lifelines. Step 13 is the slowest because it aligns every variant (`--bo-alignment` skips this part). Steps 20–22 are exploratory: the rules and the main design were not changed. Step 21 needs R with the `survival` package; the versions used are in `results/21_clustered_cox/sessionInfo.txt`. Steps 20, 22 and 23 were run with Python 3.13, pandas 2.3.3, NumPy 2.5.5, PM4Py 2.7.23.18 and lifelines 0.30.3; the hazard ratios of the main model are identical to those of step 15.

## Manual trace review

The validation samples are drawn with seed 2026 and exclude cases read in earlier checks (`results/*/validation_samples`). The manual-reading file of the final validation is `results/07_rule_validation/validation_samples/kiem_chung_cuoi_nhan_xet.csv`: one row per case, with the rule (`luat`), the sample (`nhom`: flagged or unflagged), the class (`ket_qua`: `đúng` = true signal, `báo nhầm do dữ liệu` = false alarm caused by the data, `không xác định` = undetermined) and a note on the mechanism (`ghi_chu`). The acceptance criterion and its date are in `protocol/`.

For some cases of the first reading, a large language model (Claude Sonnet 5, Anthropic) helped to summarise the event sequence and to word the notes; the researcher checked these traces and decided every class. Which cases these were was not recorded. The researcher therefore re-read all 100 flagged cases of R1, R2a, R3, R6 and R7b on 30–31 December 2026, after peer review, without AI tools and without seeing the first classes. `results/07_rule_validation/validation_samples/doc_lai_100_case.csv` lists the first class, the re-read class and note exactly as entered (`ket_qua_doc_lai`, `ghi_chu`), and, for five cases, the final class with its reason and date (`ket_qua_chot`, `ly_do_chot`, `ngay_chot`). As entered, the class was the same in 94 of 100 cases; the six differences were four delayed reversals in R1 (D020, D047, D049, D100: false alarm to true signal or undetermined) and two undetermined cases in R2a (D039, D078: to true signal). For the four R1 cases the reasons relied on, or did not fit, the 60-minute pairing label (`Loại clear`), which is an output of the rule being checked. The researcher therefore checked them again on 31 December 2026 against the raw events only, this time knowing the first classes, and settled on false alarm: the clears without a valid goods receipt offset a cancelled invoice. For D001 only the note was corrected. The final class is the same as the first in 98 of 100 cases: R1 stays at 4/16/0 and R2a changes from 16/2/2 to 18/2/0 (true signal / false alarm / undetermined); no accept or reject decision changes. Table 2 keeps the first reading. The 120 unflagged cases and the 37 cases of R5 were not re-read.

The reliability check of this reading (paper, Section 3.4) is in `cross_reading/`: a second reading, first classified by a large language model (Claude Opus 5.5) and then reviewed case by case by the second reader, covers 40 flagged cases (39 of 40 agree with the first reading, Cohen's kappa 0.66); a third reader, added later, classified every case as a true signal, including C17, a cancellation-only item the other two classified as a false alarm (all three agree on 38 of 40, Fleiss' kappa 0.32). See `cross_reading/README.md`.

R5 was validated on a stratified sample of 37 cases over four strata; its manual-reading file is `results/05_r5_debit_memo/validation_samples/r5v22_theo_tang_nhan_xet.csv`.

## Results included

Each `results/` folder contains the summary file (`tom_tat_*.txt`), small tables, the normative model (`.pnml`), validation samples and manual-reading files. Item-level files larger than 2 MB are not included; they are recreated by running the scripts.

## License

The code is released under the MIT License (see `LICENSE`). The event log is not part of this repository and keeps its own licence.

## How to cite

Please cite the paper, this archive and the dataset:

- Paper: Tran, X.-A., Nguyen, T., Nguyen, P.: When a Clear Is Not a Payment: A Mixed-Methods Analysis of Control Deviations and Payment Time in an SAP Purchase-to-Pay Event Log. TAIMMA 2027.
- Code and results, version used in the paper: Tran, X.-A., Nguyen, T., Nguyen, P.: When a Clear Is Not a Payment: code and results, v1.1-camera-ready. Zenodo (2027). https://doi.org/10.5281/zenodo.25890648
- Dataset: van Dongen, B.F.: BPI Challenge 2019. 4TU.ResearchData (2019). https://doi.org/10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1

The badge at the top links to all versions of the archive.
