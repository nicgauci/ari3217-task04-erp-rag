"""Entry 2, task 5: input drift and the model's metric per month on one time axis.

Monthly backtest of the given pipeline: each month's questions are scored on
an index of documents available by that month's end (no future documents).
Input drift: PSI of the shipper mix and of the ship-country mix of that
month's orders against a reference window (Jul 2016 - Jun 2017), plus the
stock-report density (product rows per month). Logged to MLflow as run
"monitoring-backtest"; writes reports/drift-monthly.csv, reports/drift-summary.json
and reports/figures/drift-vs-metric.png.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import matplotlib
import mlflow
import numpy as np
import pandas as pd
import yaml

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from erp_rag import evaluation as ev  # noqa: E402
from erp_rag.baseline import build_pipeline  # noqa: E402

GIVEN = "BM25 + id/month filter + type routing"
REFERENCE_END = "2017-06"
PSI_ALERT, MIN_ORDERS = 0.25, 30


def main():
    settings = yaml.safe_load((ROOT / "config/config.yaml").read_text())
    full = build_pipeline(settings, ROOT / "data")
    universe, _ = ev.question_universe(full)
    records, sizes = ev.forward_scores(settings, full, universe, GIVEN)
    metric = records.pivot_table(index="month", columns="family", values="grounded exact match")
    refusals = records.pivot_table(index="month", columns="family", values="refused")
    orders = full.invoices.assign(month=pd.to_datetime(full.invoices.order_date).dt.to_period("M").astype(str))
    ships = full.shipping.assign(month=pd.to_datetime(full.shipping.shipped_date).dt.to_period("M").astype(str))
    ref_o, ref_s = orders[orders.month <= REFERENCE_END], ships[ships.month <= REFERENCE_END]
    density = full.stock[full.stock.report == "category"].groupby("month").size()
    rows = []
    for month in metric.index:
        o, s = orders[orders.month == month], ships[ships.month == month]
        rows.append({"month": month, "orders": len(o), "shipments": len(s), "indexed_documents": sizes[month],
                     "psi_shipper": ev.psi(ref_s.shipper, s.shipper) if len(s) else np.nan,
                     "psi_country": ev.psi(ref_o.country, o.country) if len(o) else np.nan,
                     "stock_rows": int(density.get(month, 0)),
                     **{f"gem_{f.split()[0]}": metric.loc[month, f] for f in ev.FAMILIES},
                     **{f"refused_{f.split()[0]}": refusals.loc[month, f] for f in ev.FAMILIES}})
    table = pd.DataFrame(rows)
    table.to_csv(ROOT / "reports/drift-monthly.csv", index=False)

    corr = {stat: {f: float(table[stat].corr(table[f"gem_{f.split()[0]}"])) for f in ["paraphrase", "stock lookup"]}
            for stat in ["psi_shipper", "psi_country", "stock_rows", "orders"]}
    corr["refused_stock_vs_gem_stock"] = float(table.refused_stock.corr(table.gem_stock))
    misses = records[(records.family == "stock lookup") & (records["grounded exact match"] == 0)]
    summary = {
        "reference_window": f"2016-07 to {REFERENCE_END}", "months": len(table),
        "psi_alert": PSI_ALERT, "min_orders_for_psi": MIN_ORDERS,
        "psi_shipper_max": float(table.psi_shipper.max()), "psi_shipper_max_month": table.loc[table.psi_shipper.idxmax(), "month"],
        "psi_shipper_months_over_alert": table.loc[table.psi_shipper > PSI_ALERT, ["month", "orders"]].to_dict(orient="records"),
        "psi_country_median": float(table.psi_country.median()),
        "psi_country_months_over_alert": int((table.psi_country > PSI_ALERT).sum()),
        "stock_gem_min": float(table.gem_stock.min()), "stock_gem_min_month": table.loc[table.gem_stock.idxmin(), "month"],
        "stock_misses": int(len(misses)), "stock_misses_that_were_refusals": int(misses.refused.sum()),
        "stock_refusal_mean": float(table.refused_stock.mean()), "stock_refusal_max": float(table.refused_stock.max()),
        "correlations_with_monthly_metric": corr,
    }
    (ROOT / "reports/drift-summary.json").write_text(json.dumps(summary, indent=1) + "\n")

    months = pd.PeriodIndex(table.month, freq="M").to_timestamp()
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(10, 6.2), sharex=True, gridspec_kw={"height_ratios": [1, 1.25]})
    top.plot(months, table.psi_shipper, marker="o", ms=3.5, color="#1f5f8b", label="PSI, shipper mix (3 shippers)")
    top.plot(months, table.psi_country, marker="s", ms=3, color="#9a9a9a", lw=1, label="PSI, ship-country mix (21 countries)")
    top.axhline(PSI_ALERT, color="#b03a2e", ls="--", lw=1)
    top.text(months[0], PSI_ALERT + 0.05, f"alert {PSI_ALERT}", color="#b03a2e", fontsize=8)
    low = table.orders < MIN_ORDERS
    top.scatter(months[low], table.psi_shipper[low], s=55, facecolors="none", edgecolors="#b03a2e", zorder=3,
                label=f"fewer than {MIN_ORDERS} orders (PSI unreliable)")
    top.set_ylabel("Input drift (PSI)")
    top.set_yscale("symlog", linthresh=0.3)
    top.legend(fontsize=7.5, loc="upper left", frameon=False, ncol=1)
    colors = {"id lookup": "#2e7d32", "paraphrase": "#1f5f8b", "stock lookup": "#c47a00"}
    for family in ev.FAMILIES:
        bottom.plot(months, table[f"gem_{family.split()[0]}"], marker="o", ms=3.5, color=colors[family], label=family)
    bottom.bar(months, table.refused_stock, width=20, color="#c47a00", alpha=0.25, label="stock refusals (share)")
    bottom.axvspan(pd.Timestamp("2018-01-01"), months[-1] + pd.Timedelta(days=20), color="#000", alpha=0.05)
    bottom.text(pd.Timestamp("2018-01-05"), 0.18, "frozen holdout", fontsize=8, color="#444")
    bottom.axhline(0.88, color="#c47a00", ls=":", lw=1, label="stock gate floor 0.88")
    bottom.set_ylabel("Grounded exact match / refusal share")
    bottom.set_ylim(0, 1.05)
    bottom.legend(fontsize=7.5, loc="lower left", frameon=False, ncol=3)
    fig.suptitle("Input drift and the model's metric, month by month (forward index, no future documents)", fontsize=10.5)
    fig.tight_layout()
    out = ROOT / "reports/figures/drift-vs-metric.png"
    fig.savefig(out, dpi=170)

    store = Path(os.environ.get("ENTRY2_TRACKING_DIR", ROOT))
    mlflow.set_tracking_uri(f"sqlite:///{store / 'mlflow.db'}")
    mlflow.set_experiment("entry2-honest-gate")
    commit = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()
    with mlflow.start_run(run_name="monitoring-backtest") as run:
        mlflow.set_tags({"git_commit": commit, "data_sha256": settings["holdout"]["data_sha256"],
                         "holdout_sha256": settings["holdout"]["sha256"], "split": "monthly forward backtest"})
        mlflow.log_params({"retriever": GIVEN, "reference_window": summary["reference_window"],
                           "psi_alert": PSI_ALERT, "min_orders_for_psi": MIN_ORDERS})
        for i, row in table.iterrows():
            mlflow.log_metrics({k: float(row[k]) for k in table.columns if k != "month" and pd.notna(row[k])}, step=i)
        mlflow.log_artifact(str(out), "figures")
        mlflow.log_artifact(str(ROOT / "reports/drift-monthly.csv"))
        summary["run_id"] = run.info.run_id
    (ROOT / "reports/drift-summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
