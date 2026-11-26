# Deploy on Render

The repository includes a Render Blueprint (`render.yaml`). Create a new
Blueprint in Render, connect this repository, and deploy. The Blueprint uses
the free plan, generates a stable Flask secret key, and configures Python 3.12.

For a manually configured Python Web Service, use:

- Build command: `pip install -r requirements-render.txt && python render_build.py`
- Start command: `gunicorn wsgi:app --bind 0.0.0.0:$PORT --workers 1 --threads 2 --timeout 120`
- Health check path: `/healthz`
- Environment variable: `SECRET_KEY` (generate a random value in Render).
- Environment variables: `MPLBACKEND=Agg`, `OMP_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1`.

The build generates the prediction model, segment summaries, and plot from the
bundled public dataset. Model artifacts are deliberately not committed. Training
and serving use the same dependency versions, avoiding Windows-to-Linux model
serialization mismatches. Academic submissions and lecturer documents are not
included in this public hosting repository.

`wsgi.py` is the production entry point. It uses secure session cookies for
Render's HTTPS endpoint. The original `flask --app app run` command remains
available for local HTTP development.
