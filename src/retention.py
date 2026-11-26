"""IBM sample data, churn models, and customer segmentation."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json

import joblib
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "data" / "WA_FnUseC_TelcoCustomerChurn.csv"
ARTIFACTS = ROOT / "artifacts"
SEED = 42
NUMERIC = ["tenure", "MonthlyCharges"]
CATEGORICAL = ["Contract", "InternetService", "PaymentMethod"]
FEATURES = NUMERIC + CATEGORICAL
TARGET = "Churn"
THRESHOLD = 0.50
METRICS = ["Accuracy", "Churn recall", "F1"]


def load_data():
    raw = pd.read_csv(DATASET)
    clean = raw.assign(TotalCharges=pd.to_numeric(raw["TotalCharges"], errors="coerce"))
    return raw, clean


def split_data(data):
    labels = data[TARGET].map({"No": 0, "Yes": 1})
    return train_test_split(
        data[FEATURES], labels, test_size=0.20, stratify=labels, random_state=SEED
    )


def train_models(x_train, y_train):
    estimators = {
        "Majority": DummyClassifier(strategy="most_frequent"),
        "Logistic regression": LogisticRegression(max_iter=1000, random_state=SEED),
        "ReLU MLP": MLPClassifier(
            hidden_layer_sizes=(16,), activation="relu", solver="adam",
            max_iter=500, early_stopping=True, random_state=SEED,
        ),
    }
    models = {}
    for name, estimator in estimators.items():
        preprocess = ColumnTransformer([
            ("numeric", StandardScaler(), NUMERIC),
            ("categorical", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
        ])
        pipeline = Pipeline([("preprocess", preprocess), ("model", estimator)])
        with threadpool_limits(limits=1):
            models[name] = pipeline.fit(x_train, y_train)
    return models


def evaluate_models(models, x_test, y_test):
    predictions = pd.DataFrame(
        {name: model.predict(x_test) for name, model in models.items()},
        index=x_test.index,
    )
    metrics = {}
    matrices = {}
    for name, predicted in predictions.items():
        metrics[name] = [
            accuracy_score(y_test, predicted),
            recall_score(y_test, predicted, zero_division=0),
            f1_score(y_test, predicted, zero_division=0),
        ]
        matrices[name] = confusion_matrix(y_test, predicted, labels=[0, 1])
    return pd.DataFrame.from_dict(metrics, orient="index", columns=METRICS), matrices, predictions


def segment_customers(data):
    scaler = StandardScaler()
    features = scaler.fit_transform(data[NUMERIC])
    with threadpool_limits(limits=1):
        model = KMeans(n_clusters=3, random_state=SEED, n_init=10).fit(features)

    centers = scaler.inverse_transform(model.cluster_centers_)
    # Number segments by center tenure so the plot and profile order are easy to read.
    order = centers[:, 0].argsort()
    segment_ids = {cluster: segment for segment, cluster in enumerate(order, start=1)}
    groups = pd.Series(model.labels_, index=data.index).map(segment_ids).rename("Segment")
    profiles = pd.DataFrame(centers[order], columns=NUMERIC, index=range(1, 4))
    profiles.index.name = "Segment"
    profiles["Customers"] = groups.value_counts()
    # Descriptive label use only, after the clusters and centers are fixed.
    profiles["Churn rate"] = data[TARGET].eq("Yes").groupby(groups).mean()
    return groups, profiles


def segment_bins(data, groups):
    """Summarize nearby customer profiles for the interactive plot."""
    points = data[NUMERIC].join(groups).assign(
        tenure_band=lambda rows: rows["tenure"] // 4,
        charge_band=lambda rows: rows["MonthlyCharges"] // 5,
    )
    bins = points.groupby(["Segment", "tenure_band", "charge_band"]).agg(
        months=("tenure", "mean"),
        charge=("MonthlyCharges", "mean"),
        customers=("tenure", "size"),
    )
    return bins.reset_index(level="Segment").round(2).to_dict(orient="records")


def export_demo(model, profiles, figure, *, bins, directory=ARTIFACTS):
    directory.mkdir(parents=True, exist_ok=True)
    categories = model.named_steps["preprocess"].named_transformers_["categorical"].categories_
    bundle = {
        "model": model,
        "categories": dict(zip(CATEGORICAL, [list(values) for values in categories])),
    }
    # Write each file fully before replacing its previous version.
    with TemporaryDirectory(dir=directory) as temp:
        temp = Path(temp)
        joblib.dump(bundle, temp / "churn.joblib")
        (temp / "segments.json").write_text(
            json.dumps(profiles.reset_index().to_dict(orient="records")), encoding="utf-8"
        )
        (temp / "segment_bins.json").write_text(json.dumps(bins), encoding="utf-8")
        figure.savefig(temp / "segments.png", dpi=150, bbox_inches="tight")
        for artifact in temp.iterdir():
            artifact.replace(directory / artifact.name)
