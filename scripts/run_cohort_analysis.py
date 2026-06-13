"""Monthly cohort retention and LTV analysis for Olist e-commerce orders."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
OUTPUT_DIR = PROJECT_ROOT / "outputs"
IMAGE_DIR = PROJECT_ROOT / "images"


def load_orders() -> pd.DataFrame:
    orders = pd.read_csv(
        DATA_DIR / "olist_orders_dataset.csv",
        parse_dates=["order_purchase_timestamp"],
        usecols=["order_id", "customer_id", "order_status", "order_purchase_timestamp"],
    )
    customers = pd.read_csv(
        DATA_DIR / "olist_customers_dataset.csv",
        usecols=["customer_id", "customer_unique_id"],
    )
    items = pd.read_csv(
        DATA_DIR / "olist_order_items_dataset.csv",
        usecols=["order_id", "price", "freight_value"],
    )
    orders = orders[orders["order_status"] != "canceled"].merge(customers, on="customer_id")
    orders = orders.drop(columns=["customer_id"]).rename(columns={"customer_unique_id": "customer_id"})
    revenue = items.groupby("order_id", as_index=False).agg(
        order_value=("price", "sum"),
        freight=("freight_value", "sum"),
    )
    revenue["order_value"] = revenue["order_value"] + revenue["freight"]
    return orders.merge(revenue, on="order_id", how="inner")


def build_cohort_table(orders: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    orders = orders.copy()
    orders["order_month"] = orders["order_purchase_timestamp"].dt.to_period("M").dt.to_timestamp()
    first_order = orders.groupby("customer_id", as_index=False)["order_month"].min()
    first_order = first_order.rename(columns={"order_month": "cohort_month"})
    enriched = orders.merge(first_order, on="customer_id")
    enriched["period_number"] = (
        (enriched["order_month"].dt.year - enriched["cohort_month"].dt.year) * 12
        + (enriched["order_month"].dt.month - enriched["cohort_month"].dt.month)
    )
    cohort_sizes = enriched.groupby("cohort_month")["customer_id"].nunique().rename("cohort_size")
    activity = enriched.groupby(["cohort_month", "period_number"])["customer_id"].nunique().rename(
        "active_customers"
    )
    cohort_data = activity.reset_index().merge(cohort_sizes, on="cohort_month")
    cohort_data["retention_rate"] = cohort_data["active_customers"] / cohort_data["cohort_size"]
    ltv = (
        enriched.groupby(["cohort_month", "period_number"], as_index=False)
        .agg(revenue=("order_value", "sum"), orders=("order_id", "nunique"))
        .sort_values(["cohort_month", "period_number"])
    )
    ltv["cumulative_revenue"] = ltv.groupby("cohort_month")["revenue"].cumsum()
    return cohort_data, ltv


def build_summary(cohort_data: pd.DataFrame, ltv: pd.DataFrame) -> dict:
    month1_rows = cohort_data[cohort_data["period_number"] == 1]
    month1 = float(month1_rows["retention_rate"].mean()) if len(month1_rows) else 0.0
    sizes = cohort_data[cohort_data["period_number"] == 0].set_index("cohort_month")["cohort_size"]
    ltv12_total = ltv[ltv["period_number"] <= 11].groupby("cohort_month")["revenue"].sum()
    ltv12 = (ltv12_total / sizes).dropna()
    avg_ltv12 = float(ltv12.mean())
    best_cohort = ltv12.idxmax()
    best_ltv = float(ltv12.max())
    lift = (best_ltv / avg_ltv12 - 1) * 100 if avg_ltv12 else 0
    return {
        "customers_with_orders": int(sizes.sum()),
        "cohort_months": int(sizes.shape[0]),
        "month1_retention_pct": round(month1 * 100, 1),
        "avg_12m_ltv_brl": round(avg_ltv12, 2),
        "best_cohort_month": str(best_cohort.date()),
        "best_cohort_12m_ltv_brl": round(best_ltv, 2),
        "best_cohort_ltv_lift_pct": round(float(lift), 1),
    }


def plot_retention_heatmap(cohort_data: pd.DataFrame) -> None:
    pivot = cohort_data.pivot(index="cohort_month", columns="period_number", values="retention_rate")
    pivot = pivot.loc[pivot.index.sort_values()][sorted(pivot.columns)[:13]]
    plt.figure(figsize=(12, 8))
    sns.heatmap(pivot * 100, annot=True, fmt=".0f", cmap="Blues", cbar_kws={"label": "Retention (%)"})
    plt.title("Monthly cohort retention — share of cohort still purchasing")
    plt.xlabel("Months since first order")
    plt.ylabel("Acquisition cohort")
    plt.tight_layout()
    plt.savefig(IMAGE_DIR / "01_retention_heatmap.png", dpi=150)
    plt.close()


def plot_ltv_curves(ltv: pd.DataFrame, cohort_data: pd.DataFrame) -> None:
    sizes = cohort_data[cohort_data["period_number"] == 0][["cohort_month", "cohort_size"]]
    cumulative = ltv.merge(sizes, on="cohort_month")
    cumulative["ltv_per_customer"] = cumulative["cumulative_revenue"] / cumulative["cohort_size"]

    sample_cohorts = cumulative["cohort_month"].drop_duplicates().sort_values()
    idx = np.linspace(0, len(sample_cohorts) - 1, min(6, len(sample_cohorts)), dtype=int)
    sample = sample_cohorts.iloc[idx]
    plot_df = cumulative[cumulative["cohort_month"].isin(sample) & (cumulative["period_number"] <= 12)]

    plt.figure(figsize=(10, 6))
    for cohort, sub in plot_df.groupby("cohort_month"):
        plt.plot(sub["period_number"], sub["ltv_per_customer"], marker="o", label=str(cohort.date())[:7])
    plt.title("Cumulative LTV per customer by acquisition cohort")
    plt.xlabel("Months since first order")
    plt.ylabel("Cumulative revenue per customer (BRL)")
    plt.legend(title="Cohort", bbox_to_anchor=(1.02, 1), loc="upper left")
    plt.tight_layout()
    plt.savefig(IMAGE_DIR / "02_ltv_by_cohort.png", dpi=150)
    plt.close()


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    orders = load_orders()
    cohort_data, ltv = build_cohort_table(orders)
    summary = build_summary(cohort_data, ltv)

    cohort_data.to_csv(OUTPUT_DIR / "cohort_retention.csv", index=False)
    ltv.to_csv(OUTPUT_DIR / "cohort_ltv.csv", index=False)
    (OUTPUT_DIR / "headline_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    plot_retention_heatmap(cohort_data)
    plot_ltv_curves(ltv, cohort_data)

    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
