"""Summarize observed two-month churn in the Orange Belgium experiment."""
from csv import DictReader
from math import sqrt
from pathlib import Path
from statistics import NormalDist

SOURCE = "https://arxiv.org/html/2312.07206#S2"
COUNTS = Path(__file__).resolve().parents[1] / "data" / "orange_belgium_campaign_counts.csv"
GROUP_NAMES = {"control": "კონტაქტის გარეშე", "outreach": "კონტაქტზე გამოყოფილი"}


def campaign_summary():
    with COUNTS.open(encoding="utf-8", newline="") as source:
        groups = {row["group"]: (int(row["customers"]), int(row["churned"])) for row in DictReader(source)}

    rows = []
    for group in ("control", "outreach"):
        customers, churned = groups[group]
        rows.append({
            "label": GROUP_NAMES[group],
            "customers": customers,
            "churned": churned,
            "rate": churned / customers,
        })

    difference = rows[1]["rate"] - rows[0]["rate"]
    # Large-sample interval for the difference between two proportions.
    variance = sum(row["rate"] * (1 - row["rate"]) / row["customers"] for row in rows)
    margin = NormalDist().inv_cdf(0.975) * sqrt(variance)
    return rows, difference, (difference - margin, difference + margin)
