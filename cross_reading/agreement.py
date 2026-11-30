"""Agreement between the first and second reading of the 40 cross-read cases.

Usage:
    python agreement.py cross_reading_40_cases.csv

Prints percent agreement, Cohen's kappa, agreement per rule and the cases on
which the two readings differ. Classes: true signal, false alarm (data),
undetermined.
"""
import sys
import pandas as pd

CLASSES = ["true signal", "false alarm (data)", "undetermined"]


def cohen_kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((list(a).count(c) / n) * (list(b).count(c) / n) for c in CLASSES)
    return po, pe, (po - pe) / (1 - pe) if pe < 1 else float("nan")


def main(path):
    d = pd.read_csv(path, dtype=str)
    a, b = d.reader1_class, d.reader2_class
    po, pe, kappa = cohen_kappa(a, b)
    print(f"Cases: {len(d)}")
    print(f"Agreement: {(a == b).sum()}/{len(d)} ({po:.1%})")
    print(f"Expected agreement by chance: {pe:.3f}")
    print(f"Cohen's kappa: {kappa:.2f}")
    print("\nAgreement per rule:")
    for rule, g in d.groupby("rule"):
        print(f"  {rule}: {(g.reader1_class == g.reader2_class).sum()}/{len(g)}")
    print("\nCross-tabulation (rows: reader 1, columns: reader 2):")
    print(pd.crosstab(a, b).to_string())
    diff = d[a != b]
    print(f"\nDisagreements: {len(diff)}")
    for r in diff.itertuples():
        print(f"  {r.id} {r.rule} {r.case_id}: reader 1 = {r.reader1_class}; "
              f"reader 2 = {r.reader2_class}; agreed = {r.agreed_class}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "cross_reading_40_cases.csv")
