"""Local Georgian-language demo for the completed retention notebook."""
import json
import math
from pathlib import Path
from random import random
from secrets import token_hex

import joblib
import pandas as pd
from flask import Flask, redirect, render_template, request, send_file, session, url_for

from src.campaign import SOURCE as CAMPAIGN_SOURCE, campaign_summary
from src.retention import ARTIFACTS, CATEGORICAL, FEATURES, THRESHOLD
from src.simulation import (
    ACTIONS, ALPHA, GAMMA, INITIAL_STATE, STATES, action_outlook, empty_values, step,
)

FIELDS = {
    "tenure": "მომსახურების ხანგრძლივობა (თვე)",
    "MonthlyCharges": "თვიური გადასახადი ($)",
    "Contract": "კონტრაქტი",
    "InternetService": "ინტერნეტის სერვისი",
    "PaymentMethod": "გადახდის მეთოდი",
}
OPTIONS = {
    "Month-to-month": "თვიური",
    "One year": "ერთწლიანი",
    "Two year": "ორწლიანი",
    "DSL": "DSL",
    "Fiber optic": "ოპტიკურ-ბოჭკოვანი",
    "No": "ინტერნეტის გარეშე",
    "Bank transfer (automatic)": "ავტომატური საბანკო გადარიცხვა",
    "Credit card (automatic)": "ავტომატური ბარათით გადახდა",
    "Electronic check": "ელექტრონული ჩეკი",
    "Mailed check": "საფოსტო ჩეკი",
}
DEFAULTS = {
    "tenure": "12", "MonthlyCharges": "70.00", "Contract": "Month-to-month",
    "InternetService": "Fiber optic", "PaymentMethod": "Electronic check",
}
TELCO_SOURCE = "https://github.com/IBM/watsonx-ai-samples/blob/master/cpd4.5/data/customer_churn/WA_FnUseC_TelcoCustomerChurn.csv"
STATE_NAMES = {"low": "დაბალი", "medium": "საშუალო", "high": "მაღალი"}
ACTION_NAMES = {
    "discount": "ფასდაკლება", "message": "პერსონალიზებული შეტყობინება", "skip": "გამოტოვება",
}
GENERATE = 'python -m jupyter nbconvert --to notebook --execute --inplace notebooks/intellectual_system.ipynb'


def parse_profile(form, categories):
    values = {field: form.get(field, "").strip() for field in FEATURES}
    profile = {}
    errors = {}
    for field, lower, upper in [("tenure", 0, 72), ("MonthlyCharges", 18.25, 118.75)]:
        try:
            number = float(values[field])
            if not math.isfinite(number) or not lower <= number <= upper:
                raise ValueError
            if field == "tenure" and not number.is_integer():
                raise ValueError
            profile[field] = int(number) if field == "tenure" else number
        except ValueError:
            requirement = "მთელი რიცხვი" if field == "tenure" else "რიცხვი"
            errors[field] = f"შეიყვანეთ {requirement} {lower}–{upper} დიაპაზონში."
    for field in CATEGORICAL:
        if values[field] in categories[field]:
            profile[field] = values[field]
        else:
            errors[field] = "აირჩიეთ ჩამონათვალში მოცემული მნიშვნელობა."
    return profile, values, errors


def create_app(config=None):
    app = Flask(__name__)
    app.config.from_mapping(SECRET_KEY=token_hex(32), ARTIFACT_DIR=ARTIFACTS)
    if config:
        app.config.update(config)
    directory = Path(app.config["ARTIFACT_DIR"])

    def missing(title):
        return render_template("missing.html", title=title, command=GENERATE), 503

    def read_profiles():
        return json.loads((directory / "segments.json").read_text(encoding="utf-8"))

    @app.get("/")
    def overview():
        try:
            profiles = read_profiles()
        except FileNotFoundError:
            profiles = []
        return render_template(
            "overview.html", title="მომხმარებელთა შენარჩუნება",
            profiles=profiles, highest_churn=max(profiles, key=lambda row: row["Churn rate"], default=None),
            telco_source=TELCO_SOURCE, campaign_source=CAMPAIGN_SOURCE,
        )

    @app.route("/predict", methods=["GET", "POST"])
    def predict():
        try:
            bundle = joblib.load(directory / "churn.joblib")
        except FileNotFoundError:
            return missing("გადინების პროგნოზი")

        categories = bundle["categories"]
        values, errors = DEFAULTS, {}
        probability = None
        if request.method == "POST":
            profile, values, errors = parse_profile(request.form, categories)
            if not errors:
                model = bundle["model"]
                probability = float(model.predict_proba(pd.DataFrame([profile], columns=FEATURES))[0, 1])
        return render_template(
            "predict.html", title="გადინების პროგნოზი", fields=FIELDS,
            categories=categories, options=OPTIONS, values=values, errors=errors,
            probability=probability, threshold=THRESHOLD,
        ), 400 if errors else 200

    @app.get("/segments")
    def segments():
        try:
            profiles = read_profiles()
            bins = json.loads((directory / "segment_bins.json").read_text(encoding="utf-8"))
        except FileNotFoundError:
            return missing("მომხმარებელთა სეგმენტები")
        return render_template(
            "segments.html", title="მომხმარებელთა სეგმენტები", profiles=profiles,
            bins=bins, total=sum(row["Customers"] for row in profiles),
            highest_churn=max(profiles, key=lambda row: row["Churn rate"]),
        )

    @app.get("/segments/plot.png")
    def segment_plot():
        try:
            return send_file(directory / "segments.png", mimetype="image/png", max_age=0)
        except FileNotFoundError:
            return missing("მომხმარებელთა სეგმენტები")

    @app.route("/simulation", methods=["GET", "POST"])
    def simulation():
        current = session.get("simulation")
        if current is None:
            current = {"state": INITIAL_STATE, "values": empty_values(), "turn": 0, "last": None}
        current.setdefault("episode", 1)
        current.setdefault("attempts", {state: dict.fromkeys(ACTIONS, 0) for state in STATES})
        current.setdefault("history", [])

        error = None
        if request.method == "POST":
            action = request.form.get("action")
            if action == "reset":
                session.pop("simulation", None)
                return redirect(url_for("simulation"), code=303)
            if action == "new_episode":
                if current["state"] is None:
                    current.update(state=INITIAL_STATE, episode=current["episode"] + 1, turn=0, last=None)
                    session["simulation"] = current
                    return redirect(url_for("simulation", _anchor="simulation-actions"), code=303)
                error = "ახალი აბონენტი ხელმისაწვდომია მიმდინარე ეპიზოდის დასრულების შემდეგ."
            elif action not in ACTIONS:
                error = "აირჩიეთ მოქმედება."
            elif current["state"] is None:
                error = "გასაგრძელებლად დაიწყეთ ახალი ეპიზოდი."
            else:
                result = step(current["values"], current["state"], action, random())
                turn = current["turn"] + 1
                current["attempts"][result["state"]][action] += 1
                history = {
                    "episode": current["episode"], "turn": turn, "action": action,
                    "retained": result["retained"], "reward": result["reward"],
                }
                current.update(
                    state=result["next_state"], turn=turn, last=result,
                    history=[*current["history"][-4:], history],
                )
                session["simulation"] = current
                return redirect(url_for("simulation", _anchor="simulation-result"), code=303)

        state = current["state"]
        outlook = {action: action_outlook(state, action) for action in ACTIONS} if state else {}
        best = max(outlook, key=lambda action: outlook[action]["expected_reward"]) if outlook else None
        last = current["last"]
        previous = action_outlook(last["state"], last["action"]) if last else None
        campaign, difference, interval = campaign_summary()
        return render_template(
            "simulation.html", title="შენარჩუნების სიმულაცია", current=current,
            states=STATES, actions=ACTIONS, state_names=STATE_NAMES, action_names=ACTION_NAMES,
            outlook=outlook, best=best, previous=previous, alpha=ALPHA, gamma=GAMMA, error=error,
            campaign=campaign, difference=difference, interval=interval, campaign_source=CAMPAIGN_SOURCE,
        ), 400 if error else 200

    return app
