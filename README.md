# Intellectual System

A Georgian-language Flask demo of customer churn prediction, K-Means customer
segmentation, and a synthetic Q-learning retention environment.

## Deploy on Render

Create a new **Blueprint** in Render and select this repository. The included
`render.yaml` configures a free Python web service and generates its session
secret. See [RENDER.md](RENDER.md) for manual Web Service settings.

- Python: 3.12
- Build: `pip install -r requirements-render.txt && python render_build.py`
- Start: `gunicorn wsgi:app --bind 0.0.0.0:$PORT --workers 1 --threads 2 --timeout 120`
- Health check: `/healthz`

The build trains the demo models and generates segment summaries from the
bundled IBM sample data. Model artifacts are not committed. The app exposes
`/predict`, `/segments`, and `/simulation`.

The public repository contains hosting files only. Academic submissions,
lecturer instructions, and internal project guidance are excluded.

## Data and limitations

The [IBM Telco Customer Churn sample](https://github.com/IBM/watsonx-ai-samples/blob/master/cpd4.5/data/customer_churn/WA_FnUseC_TelcoCustomerChurn.csv)
is bundled with its source license in `data/IBM-SAMPLE-LICENSE.txt`.
The Orange Belgium campaign summary is sourced in `src/campaign.py`.
The Q-learning environment uses explicitly synthetic probabilities and costs;
its action values do not establish real campaign effectiveness.

The bundled Noto font license is in `static/OFL.txt`.
