"""Hình 3: HR của năm dấu hiệu dưới bốn mô hình Cox, khoảng tin cậy theo cụm nhà cung cấp (đọc kết quả bước 21)."""
import sys
from pathlib import Path
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mt
from matplotlib.lines import Line2D
import pandas as pd

KQ = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("results")
RA = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("results/19_figure3")
RA.mkdir(parents=True, exist_ok=True)
mpl.rcParams.update({"font.family": "serif", "font.serif": ["cmr10"], "mathtext.fontset": "cm",
                     "axes.formatter.use_mathtext": True, "axes.unicode_minus": False, "font.size": 8,
                     "legend.fontsize": 8, "pdf.fonttype": 42, "axes.linewidth": 0.6})
hr = pd.read_csv(KQ / "21_clustered_cox/cox_clustered.csv")
sig = [("R2a", "R2a: block removed before GR"), ("R3", "R3: price change after invoice"),
       ("lam_lai", "Invoice rework"), ("R6", "R6: creator = GR poster"), ("R7b", "R7b: vendor invoice before PO")]
mod = [("main", "o", "k", "Main"), ("main + invoice status", "D", "0.55", "+ invoice status"),
       ("vendor-stratified", "s", "w", "Vendor-stratified"), ("common origin", "^", "w", "Common origin")]
fig, ax = plt.subplots(figsize=(4.6, 2.15))
y, ticks = 0.0, []
for i, (v, _) in enumerate(sig):
    if i % 2:
        ax.axhspan(y - 0.81, y + 0.19, color="0.94", lw=0)
    for j, (m, mk, fc, _) in enumerate(mod):
        r = hr[(hr["model"] == m) & (hr["signal"] == v)].iloc[0]
        ax.errorbar(r.HR, y - j * 0.21, xerr=[[r.HR - r.vendor_low], [r.vendor_high - r.HR]], fmt=mk, color="k", mfc=fc,
                    mec="k", ms=3.6, capsize=1.5, lw=0.7, mew=0.6)
    ticks.append(y - 0.315)
    y -= 1.0
ax.axvline(1, color="0.45", ls="--", lw=0.6)
ax.set_xscale("log")
ax.set_xlim(0.27, 9.5)
ax.set_xticks([0.3, 0.5, 1, 2, 4, 8])
ax.set_xticklabels(["0.3", "0.5", "1", "2", "4", "8"])
ax.xaxis.set_minor_formatter(mt.NullFormatter())
ax.set_yticks(ticks)
ax.set_yticklabels([l for _, l in sig])
ax.set_ylim(y + 0.19, 0.19)
ax.set_xlabel("Hazard ratio of payment (log scale; HR $>$ 1 = faster payment)")
ax.tick_params(length=2, width=0.6)
ax.legend(handles=[Line2D([], [], marker=mk, ls="", color="k", mfc=fc, mec="k", ms=3.6, label=t) for _, mk, fc, t in mod],
          ncol=4, frameon=False, loc="lower center", bbox_to_anchor=(0.3, 1.0), handletextpad=0.2, columnspacing=1.0,
          borderaxespad=0.2)
fig.savefig(RA / "fig3_forest.pdf", bbox_inches="tight", pad_inches=0.02)
fig.savefig(RA / "fig3_forest.png", dpi=200, bbox_inches="tight", pad_inches=0.02)
