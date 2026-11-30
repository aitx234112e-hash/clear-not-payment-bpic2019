"""Agreement among the three readings of the 40 cross-read cases.

Usage:
    python agreement_3_readers.py cross_reading_40_cases_3_readers.csv

Prints, for each pair of readers, percent agreement and Cohen's kappa; for
all three readers, the share of cases on which all three agree and Fleiss'
kappa; agreement per rule; and the cases on which the readings differ.
Classes: true signal, false alarm (data), undetermined.
"""
import sys
from itertools import combinations
import pandas as pd

CLASSES = ["true signal", "false alarm (data)", "undetermined"]
READERS = ["reader1_class", "reader2_class", "reader3_class"]


def cohen_kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((list(a).count(c) / n) * (list(b).count(c) / n) for c in CLASSES)
    return po, pe, (po - pe) / (1 - pe) if pe < 1 else float("nan")


def fleiss_kappa(d):
    n_raters = len(READERS)
    counts = pd.DataFrame({c: (d[READERS] == c).sum(axis=1) for c in CLASSES})
    p_i = ((counts ** 2).sum(axis=1) - n_raters) / (n_raters * (n_raters - 1))
    p_bar = p_i.mean()
    p_j = counts.sum() / (len(d) * n_raters)
    pe = (p_j ** 2).sum()
    return p_bar, pe, (p_bar - pe) / (1 - pe) if pe < 1 else float("nan")


def main(path):
    d = pd.read_csv(path, dtype=str)
    print(f"Cases: {len(d)}")
    print("\nClass counts per reader:")
    print(pd.DataFrame({r: d[r].value_counts() for r in READERS}).fillna(0).astype(int).to_string())
    print("\nPairwise:")
    for x, y in combinations(READERS, 2):
        po, pe, k = cohen_kappa(d[x], d[y])
        print(f"  {x[:7]} vs {y[:7]}: {(d[x] == d[y]).sum()}/{len(d)} ({po:.1%}), "
              f"pe = {pe:.3f}, Cohen's kappa = {k:.2f}")
    all3 = (d[READERS].nunique(axis=1) == 1)
    p_bar, pe, fk = fleiss_kappa(d)
    print(f"\nAll three agree: {all3.sum()}/{len(d)} ({all3.mean():.1%})")
    print(f"Fleiss' kappa: {fk:.2f} (mean pairwise agreement {p_bar:.3f}, pe = {pe:.3f})")
    print("\nAll three agree, per rule:")
    for rule, g in d.groupby("rule"):
        print(f"  {rule}: {(g[READERS].nunique(axis=1) == 1).sum()}/{len(g)}")
    diff = d[~all3]
    print(f"\nCases where the readings differ: {len(diff)}")
    for r in diff.itertuples():
        print(f"  {r.id} {r.rule} {r.case_id}: reader 1 = {r.reader1_class}; "
              f"reader 2 = {r.reader2_class}; reader 3 = {r.reader3_class}; "
              f"agreed = {r.agreed_class}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "cross_reading_40_cases_3_readers.csv")
