"""Prepare the Manufacturing Line Productivity workbook for analysis and Power BI.

Reads the four source tables, validates them, standardises the batch timings,
reshapes Line Downtime from wide to long format and writes a star schema to ../data.

Usage:
    python prepare_data.py [path/to/Manufacturing_Line_Productivity.xlsx]
"""

import sys
from datetime import datetime, time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = ROOT.parent / "Manufacturing_Line_Productivity.xlsx"
OUTPUT_DIR = ROOT / "data"
DELAY_THRESHOLD = 1.5  # Batch flagged when actual duration is at least 1.5x the minimum.


def load(source: Path) -> dict[str, pd.DataFrame]:
    book = pd.ExcelFile(source)
    downtime = book.parse("Line downtime", header=1)
    downtime = downtime.rename(columns={downtime.columns[0]: "Batch"})
    downtime.columns = ["Batch"] + [int(c) for c in downtime.columns[1:]]
    return {
        "productivity": book.parse("Line productivity"),
        "products": book.parse("Products"),
        "factors": book.parse("Downtime factors"),
        "downtime": downtime,
    }


def to_time(value) -> time:
    """Return a time; one End Time is stored as a 1900-01-01 date-time in the source."""
    return value.time() if isinstance(value, datetime) else value


def validate(t: dict[str, pd.DataFrame]) -> None:
    lp, pr, fa, ld = t["productivity"], t["products"], t["factors"], t["downtime"]
    checks = {
        "No missing values in Line productivity": lp.notna().all().all(),
        "Batch IDs unique in Line productivity": lp["Batch"].is_unique,
        "Batch IDs unique in Line downtime": ld["Batch"].is_unique,
        "Same batches in both fact tables": set(lp["Batch"]) == set(ld["Batch"]),
        "All products exist in Products": lp["Product"].isin(pr["Product"]).all(),
        "Product IDs unique": pr["Product"].is_unique,
        "Factor IDs unique": fa["Factor"].is_unique,
        "Downtime columns match factor IDs": set(ld.columns[1:]) == set(fa["Factor"]),
        "Downtime minutes non-negative": (ld.iloc[:, 1:].fillna(0) >= 0).all().all(),
    }
    for name, passed in checks.items():
        print(f"[{'PASS' if passed else 'FAIL'}] {name}")
    if not all(checks.values()):
        raise ValueError("Validation failed.")


def build(t: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    products = t["products"].rename(columns={"Min batch time": "MinBatchMinutes"})
    factors = t["factors"].rename(columns={"Operator Error": "OperatorError"})

    # Wide to long: one row per batch and factor. Blank cells mean no downtime was recorded.
    downtime = (
        t["downtime"]
        .melt(id_vars="Batch", var_name="Factor", value_name="DowntimeMinutes")
        .fillna({"DowntimeMinutes": 0})
        .astype({"Factor": int, "DowntimeMinutes": int})
        .sort_values(["Batch", "Factor"])
        .reset_index(drop=True)
    )
    downtime["Occurred"] = (downtime["DowntimeMinutes"] > 0).astype(int)

    batches = t["productivity"].copy()
    batches["Date"] = pd.to_datetime(batches["Date"]).dt.date
    start = batches.apply(lambda r: datetime.combine(r["Date"], to_time(r["Start Time"])), axis=1)
    end = batches.apply(lambda r: datetime.combine(r["Date"], to_time(r["End Time"])), axis=1)
    end = end.where(end > start, end + pd.Timedelta(days=1))  # Batches that cross midnight.
    batches["StartDateTime"] = start
    batches["EndDateTime"] = end
    batches["ActualMinutes"] = ((end - start).dt.total_seconds() / 60).astype(int)
    batches = batches.merge(products[["Product", "MinBatchMinutes"]], on="Product", how="left")
    batches["ExcessMinutes"] = batches["ActualMinutes"] - batches["MinBatchMinutes"]
    batches["RecordedDowntimeMinutes"] = batches["Batch"].map(
        downtime.groupby("Batch")["DowntimeMinutes"].sum()
    )
    batches["UnexplainedMinutes"] = batches["ExcessMinutes"] - batches["RecordedDowntimeMinutes"]
    batches["EfficiencyPct"] = (batches["MinBatchMinutes"] / batches["ActualMinutes"] * 100).round(1)
    batches["SignificantDelay"] = (
        batches["ActualMinutes"] >= DELAY_THRESHOLD * batches["MinBatchMinutes"]
    ).map({True: "Yes", False: "No"})
    batches = batches[
        ["Batch", "Date", "Product", "Operator", "StartDateTime", "EndDateTime", "ActualMinutes",
         "MinBatchMinutes", "ExcessMinutes", "RecordedDowntimeMinutes", "UnexplainedMinutes",
         "EfficiencyPct", "SignificantDelay"]
    ]

    print(f"Batches crossing midnight: {(batches['EndDateTime'].dt.date > batches['Date']).sum()}")
    print(f"Batches where excess time differs from recorded downtime: {(batches['UnexplainedMinutes'] != 0).sum()}")
    return {"batches": batches, "downtime": downtime, "products": products, "downtime_factors": factors}


def main() -> None:
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_SOURCE
    tables = load(source)
    validate(tables)
    OUTPUT_DIR.mkdir(exist_ok=True)
    for name, frame in build(tables).items():
        frame.to_csv(OUTPUT_DIR / f"{name}.csv", index=False)
        print(f"Wrote {name}.csv ({len(frame)} rows)")


if __name__ == "__main__":
    main()
