"""Steps 20-22: checks added after peer review (exploratory; the frozen rules and the main design are unchanged).

Usage, from the repository root:
    python src/reviewer_checks.py prepare   # step 20: pairing audit; also writes the counting-process files for steps 21-22
    Rscript src/reviewer_cox.R              # step 21: Cox models with standard errors clustered by vendor and by purchase order
    python src/reviewer_checks.py rmst      # step 22: landmark RMST differences with cluster-bootstrap intervals
Then run python src/make_figure3.py for Fig. 3.
Counting-process files (about 70 MB each) go to results/21_clustered_cox/tmp and are not committed.
"""
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

import cau_hinh
import g4_kiem_tra as g4
import g5_kiem_tra as g5
import g8_kiem_tra as g8
import kiem_chung_cuoi as kc
import sq2_tuan_thu as sq2
import sq3_thoi_gian as s3
from r5_v2_phan_loai_clear import (CANCEL_GR, CANCEL_IR, CLEAR, GR, IR, buoc2_moc_trich_xuat, loc_pham_vi,
                                   phan_loai_clear, r1_theo_clear, sap_xep)

warnings.filterwarnings("ignore")
AUDIT, COX, RMST = (Path("results") / n for n in ["20_pairing_audit", "21_clustered_cox", "22_rmst_bootstrap"])
TMP = COX / "tmp"
DAY = pd.Timedelta(days=1)
TV = s3.LUAT_TV
CTRL = (["nhanh_b", "nhanh_khac"] + [f"hm_{i}" for i in range(1, 8)]
        + ["hm_khac", "nhieu_gr_ir", "log_gia_tri", "gia_tri_0", "log_quy_mo_ncc"])
SEED, B = 2026, 500


def item_table(ev, pv, moc, delta=60):
    g4.DELTA = delta
    if delta != 60:
        s3.KY_VONG = {}
    d, _, top = s3.chuan_bi(ev, pv, moc, lambda *a: None)
    ks, _ = s3.bien_kiem_soat(d, top)
    d = d.join(ks.add_prefix("c_"))
    first = ev.drop_duplicates("case").set_index("case").reindex(d.index)
    d["vendor"], d["spend"] = first["vendor"].astype(str), first["spend_area"].astype(str)
    d["po"] = d.index.str.rsplit("_", n=1).str[0]
    d["s_ir"] = (d["ir1"] - d["dau_po"]) / DAY
    dele = ev[ev["act"] == "Delete Purchase Order Item"].groupby("case")["ts"].max().reindex(d.index)
    d["t_del"] = (dele - d["dau_po"]) / DAY
    d["t_adm"] = (pd.Timestamp(moc) - d["dau_po"]) / DAY
    d["t_pay"] = (d["cuoi_clear_tt"] - d["dau_po"]) / DAY
    return d


def write_segments(x, name, extra=(), r6_tv=False):
    """Counting-process file: one row per item and interval; 'ir' switches from 0 to 1 at the first invoice receipt."""
    x = x.copy()
    x["id"] = np.arange(len(x))
    x["S_ir"] = s3.ngay_chia(x["s_ir"], x["t"])
    tv = TV + ["ir"] + (["R6"] if r6_tv else [])
    b = x[["id", "T", "E", "po", "vendor"] + ["S_" + l for l in tv] + list(extra)].copy()
    b["stratum"] = g8.tang_ncc(x["vendor"])
    for k in CTRL:
        b[k] = x["c_" + k]
    if not r6_tv:
        b["R6"] = x["co_R6"].astype(float)
    b["R7b"] = x["co_R7b"].astype(float)
    s3.dang_dai(b.reset_index(drop=True), tv).to_csv(TMP / f"{name}.csv", index=False)
    print(f"{name}: {len(x):,} items, {int(x['E'].sum()):,} payments", flush=True)


def pairing_audit(ev, pv):
    c = ev[ev["act"] == CANCEL_IR].reset_index()
    k = ev[ev["act"] == CLEAR].reset_index()
    m = c[["case", "index", "ts"]].merge(k[["case", "index", "ts"]], on="case", suffixes=("_c", "_k"))
    m["gap"] = (m["ts_k"] - m["ts_c"]).dt.total_seconds() / 60
    rows, ref = [], None
    for delta in [60, 30, 120, 1000, 1440]:
        lab, unpaired, _ = phan_loai_clear(ev, delta)
        q = m[(m["gap"] >= 0) & (m["gap"] <= delta)]
        a, b = q.groupby("index_c").size(), q.groupby("index_k").size()
        amb = q[q["index_c"].isin(a.index[a > 1]) | q["index_k"].isin(b.index[b > 1])]["case"].nunique()
        st = g5.trang_thai_cac_dinh_nghia(g5.so_lieu_case(ev, pv, lab))["moi"]
        if ref is None:
            ref = (lab, st)
        rows.append({"delta_min": delta, "paired_clears": int((lab == "bu_tru_huy").sum()),
                     "unpaired_cancellations": len(unpaired), "ambiguous_items": amb,
                     "clears_relabelled_vs_60": int((lab != ref[0]).sum()),
                     "items_with_status_changed_vs_60": int((st != ref[1]).sum()),
                     "completed": int((st == "Hoàn tất").sum()),
                     "R1": len(r1_theo_clear(ev, lab.index[lab == "thanh_toan"])),
                     "R5": len(g4.r5_v22(g4.dem_r5(ev, lab))[0])})
    pd.DataFrame(rows).sort_values("delta_min").to_csv(AUDIT / "pairing_audit.csv", index=False)
    s = lambda a: set(ev.loc[ev["act"] == a, "case"])
    n = c.groupby("case").size()
    orphan = (s(CANCEL_IR) - s(IR)) | (s(CANCEL_GR) - s(GR))
    facts = {"items_with_invoice_cancellation": len(n), "items_with_2plus_cancellations": int((n > 1).sum()),
             "items_with_cancellation_but_no_cancelled_event": len(orphan)}
    pd.Series(facts).to_csv(AUDIT / "cancellation_counts.csv", header=["items"])
    print(facts)


def prepare(log):
    for p in [AUDIT, TMP, RMST]:
        p.mkdir(parents=True, exist_ok=True)
    raw = sq2.doc_log(log)
    moc, _, _ = buoc2_moc_trich_xuat(raw, None)
    pv = loc_pham_vi(raw, "companyID_0000", moc)
    ev = sap_xep(raw[raw["case"].isin(pv)])
    pairing_audit(ev, pv)
    d = item_table(ev, pv, moc)
    x, _ = s3.tap_phan_tich(d, "tt_moi", moc)
    cl = [{"set": "analysis set", "items": len(x), "purchase_orders": x["po"].nunique(), "vendors": x["vendor"].nunique()},
          {"set": "scope", "items": len(d), "purchase_orders": d["po"].nunique(), "vendors": d["vendor"].nunique()}]
    for l in s3.LUAT_SQ3:
        y = x[x["co_" + l]]
        cl.append({"set": l, "items": len(y), "purchase_orders": y["po"].nunique(), "vendors": y["vendor"].nunique()})
    pd.DataFrame(cl).to_csv(COX / "clusters.csv", index=False)
    gone = d[d["tt_moi"] == "Bị xóa"]
    facts = {"deleted_items": len(gone), "deleted_without_invoice_receipt": int(gone["s_ir"].isna().sum())}
    facts.update({f"deleted_with_{l}_signal": int((gone["s_" + l].notna() if l in TV else gone["co_" + l]).sum())
                  for l in s3.LUAT_SQ3})
    facts.update({"analysis_items": len(x), "analysis_completed": int(x["E"].sum()),
                  "analysis_censored": int((x["E"] == 0).sum())})
    pd.Series(facts).to_csv(COX / "sample_counts.csv", header=["items"], index_label="quantity")
    write_segments(x, "main")
    write_segments(x, "r6_time_varying", r6_tv=True)
    write_segments(x[~x["co_huy"]], "no_cancellations")
    write_segments(x[~x["vendor"].isin(g8.HAI_NCC_R6)], "without_two_R6_vendors")
    write_segments(s3.tap_phan_tich(d, "tt_cu", moc)[0], "debit_memo_status")
    # common time origin (earlier of item creation and vendor invoice date)
    vi = kc.dau(ev, kc.VENDOR_INV).reindex(x.index)
    z = g8.doi_moc(x, pd.concat([x["dau_po"], vi], axis=1).min(axis=1), moc)
    z["s_ir"] += z["lech_moc"]
    write_segments(z, "common_origin")
    write_segments(z[z["vendor"] != g8.NCC_R7], "common_origin_without_0550")
    # clock started at the first invoice receipt
    q = x[x["s_ir"].notna() & (x["s_ir"] < x["t"])].copy()
    ir = q["s_ir"].copy()
    q["t"] = q["t"] - ir
    q["T"] = np.ceil(q["t"]).clip(lower=1)
    for l in TV:
        q["s_" + l] -= ir
        q["S_" + l] = s3.ngay_chia(q["s_" + l], q["t"])
    q["s_ir"], q["log_ir_day"] = 0.0, np.log1p(ir.clip(lower=0))
    write_segments(q, "invoice_origin", ["log_ir_day"])
    # deleted items: censored at deletion (cause-specific) or kept at risk until extraction (subdistribution)
    done, gone = d["tt_moi"] == "Hoàn tất", d["tt_moi"] == "Bị xóa"
    for name, td in [("deleted_censored", d["t_del"]), ("deleted_subdistribution", d["t_adm"])]:
        y = d.copy()
        y["t"] = np.where(done, d["t_pay"], np.where(gone, td, d["t_adm"]))
        y = y[y["t"] > 0]
        y["T"], y["E"] = np.ceil(y["t"]).clip(lower=1), (y["tt_moi"] == "Hoàn tất").astype(int)
        for l in TV:
            y["S_" + l] = s3.ngay_chia(y["s_" + l], y["t"])
        write_segments(y, name)
    x["T_common"], x["vendor"] = z["T"], x["vendor"]
    x[["T", "E", "t", "T_common", "po", "vendor", "spend", "s_ir", "s_R2a", "s_R3", "s_lam_lai", "co_R6", "co_R7b"]
      ].reset_index(drop=True).to_pickle(TMP / "items.pkl")
    d2 = item_table(ev, pv, moc, 1440)
    write_segments(s3.tap_phan_tich(d2, "tt_moi", moc)[0], "delta_1_day")


def rmst(T, E, w, h):
    n, e = np.bincount(T, weights=w, minlength=h + 1), np.bincount(T, weights=w * E, minlength=h + 1)
    r = n[::-1].cumsum()[::-1]
    return np.cumprod(1 - np.divide(e, r, out=np.zeros_like(e), where=r > 0))[:h].sum()


def rmst_all():
    x = pd.read_pickle(TMP / "items.pkl")
    rows = []

    def run(name, keep, flag, T, h):
        keep = keep.values
        T, E = T[keep].clip(upper=2000).astype(int).values, x["E"][keep].values.astype(float)
        g = flag[keep].values.astype(bool)
        f = lambda w: rmst(T[g], E[g], w[g], h) - rmst(T[~g], E[~g], w[~g], h)
        r = {"analysis": name, "flagged": int(g.sum()), "comparison": int((~g).sum()), "horizon": h,
             "difference": f(np.ones(len(T)))}
        for c in ["po", "vendor"]:
            code, _ = pd.factorize(x[c][keep])
            K, rng = code.max() + 1, np.random.default_rng(SEED)
            b = [f(np.bincount(rng.integers(0, K, K), minlength=K)[code].astype(float)) for _ in range(B)]
            r[c + "_clusters_flagged"] = len(set(code[g]))
            r[c + "_low"], r[c + "_high"] = np.percentile(b, [2.5, 97.5])
        rows.append(r)
        print({k: round(v, 1) if isinstance(v, float) else v for k, v in r.items()}, flush=True)

    lm, inv30, everyone = x["t"] > 30, x["s_ir"] <= 30, pd.Series(True, index=x.index)
    for l in TV:
        run(f"{l}, day-30 landmark", lm, x["s_" + l] <= 30, x["T"] - 30, 150)
    run("R3, day-30 landmark, invoice received by day 30", lm & inv30, x["s_R3"] <= 30, x["T"] - 30, 150)
    run("R6, all items", everyone, x["co_R6"], x["T"], 180)
    run("R6, within the two vendors", x["vendor"].isin(g8.HAI_NCC_R6), x["co_R6"], x["T"], 180)
    run("R7b, all items", everyone, x["co_R7b"], x["T"], 180)
    run("R7b, common origin without vendorID_0550", x["vendor"] != g8.NCC_R7, x["co_R7b"], x["T_common"], 180)
    left = x["t"] - x["s_ir"]
    m, g = x["s_ir"].notna() & (left > 14), (x["s_R3"] - x["s_ir"]) <= 14
    T = np.ceil(left - 14).clip(lower=1).fillna(1)
    run("R3, landmark 14 days after invoice", m, g, T, 120)
    for sp in x["spend"][m & g].value_counts().index[:4]:
        run(f"R3, landmark 14 days after invoice, {sp}", m & (x["spend"] == sp), g, T, 120)
    pd.DataFrame(rows).to_csv(RMST / "rmst_cluster_bootstrap.csv", index=False)
    late = lm & ~(x["s_R3"] <= 30) & x["s_R3"].notna() & (x["s_R3"] < x["t"])
    pd.Series({"landmark_items": int(lm.sum()), "R3_flagged_by_day_30": int((lm & (x["s_R3"] <= 30)).sum()),
               "R3_first_flagged_after_day_30": int(late.sum()),
               "not_flagged_by_day_30_with_invoice_by_day_30": int((lm & inv30 & ~(x["s_R3"] <= 30)).sum())}
              ).to_csv(RMST / "landmark_counts.csv", header=["items"], index_label="quantity")


if __name__ == "__main__":
    step = sys.argv[1] if len(sys.argv) > 1 else ""
    if step == "prepare":
        prepare(sys.argv[2] if len(sys.argv) > 2 else cau_hinh.LOG)
    elif step == "rmst":
        rmst_all()
    else:
        sys.exit(__doc__)
