"""Rebuild demo artifacts using the deployment's own Python environment."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.retention import (
    export_demo, load_data, segment_bins, segment_customers, split_data, train_models,
)


def main():
    _, data = load_data()
    x_train, _, y_train, _ = split_data(data)
    models = train_models(x_train, y_train)
    groups, profiles = segment_customers(data)
    bins = segment_bins(data, groups)
    assert profiles["Customers"].sum() == len(data)
    assert sum(row["customers"] for row in bins) == len(data)

    figure, axis = plt.subplots(figsize=(7.8, 4.2), layout="constrained")
    for segment, color in zip(profiles.index, ["#a86f0c", "#2f70bb", "#1b6c80"]):
        members = data.loc[groups.eq(segment)]
        axis.scatter(
            members["tenure"], members["MonthlyCharges"], color=color,
            s=9, alpha=0.36, linewidths=0, label=f"Segment {segment}",
        )
    axis.scatter(
        profiles["tenure"], profiles["MonthlyCharges"], color="#17222b",
        marker="X", s=100, edgecolors="white", linewidths=1, label="Center",
    )
    axis.set(xlabel="Tenure (months)", ylabel="Monthly charges ($)")
    axis.legend(loc="upper left", frameon=False, ncols=2)
    export_demo(models["Logistic regression"], profiles, figure, bins=bins)
    plt.close(figure)
    print(f"Built prediction and segmentation artifacts for {len(data):,} customers.")


if __name__ == "__main__":
    main()
