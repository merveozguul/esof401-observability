# ESOF401 Final Assignment - From Code to Production

**Student:** Merve Özgül · **Student ID:** 20232022024

A small calculator / unit-converter web API that is **packaged** (Docker), **deployed automatically** (GitHub Actions) and **observed** (Prometheus + Grafana for metrics, Grafana Loki for logs).

| Phase | Tool | Files |
|---|---|---|
| Packaging | Docker + Docker Compose | `Dockerfile`, `docker-compose.yml` |
| Deployment (CI/CD) | GitHub Actions | `.github/workflows/ci.yml` |
| Monitoring | Prometheus + Grafana | `prometheus/`, `grafana/` |
| Logging (bonus) | Grafana Loki + Grafana Alloy | `loki/`, `alloy/` |

## Architecture

```
 git push ──► GitHub Actions (test ► build image ► smoke test ► push to GHCR)

 curl / browser ──► [ app :5000 ] ──/metrics──► [ Prometheus :9090 ] ──► [ Grafana :3000 ]
                        │                                                     ▲
                        └── JSON logs (stdout) ► [ Alloy ] ► [ Loki :3100 ] ───┘
```

## The application

| Endpoint | Description |
|---|---|
| `GET /calculate?op=add&a=2&b=3` | `op` is `add`, `subtract`, `multiply`, `divide` or `power`. Optional `delay_ms` (max 2000) simulates a slow request. |
| `GET /convert?value=10&from=km&to=mi` | Length (`m km mi ft`), mass (`kg lb g`), temperature (`c f k`). |
| `GET /health` | Application status as JSON. |
| `GET /metrics` | Prometheus metrics. |

Logs are one JSON object per line with levels `INFO`, `WARNING` (4xx) and `ERROR` (5xx) and always contain the student ID.

## Run everything

Requirements: Docker with Docker Compose (8 GB RAM recommended).

```bash
git clone <this repository>
cd <repository folder>
cp .env.example .env          # optional: change the Grafana password
docker compose up -d --build
```

| Service | URL | Login |
|---|---|---|
| Application | http://localhost:5000/health | – |
| Prometheus | http://localhost:9090 (Status → Targets) | – |
| Grafana | http://localhost:3000 | `admin` / value of `GRAFANA_ADMIN_PASSWORD` (default `admin`) |

Generate traffic (normal requests, 400 errors, 500 errors and slow requests):

```bash
python scripts/generate_traffic.py 30      # Windows / macOS / Linux (Python 3 only)
./scripts/generate_traffic.sh 30           # alternative for Linux / macOS / Git Bash
```

Then open Grafana → Dashboards → **ESOF401** → *App Dashboard*. Metrics panels fill within seconds; the log panel at the bottom has a **Log level** filter (INFO / WARNING / ERROR).

Stop: `docker compose down`.

## Run tests locally

```bash
pip install -r app/requirements.txt -r requirements-dev.txt
python -m pytest -v
```

## CI/CD pipeline

`.github/workflows/ci.yml` runs on every push and pull request:

1. **test** – install dependencies, run `pytest`.
2. **package** – build the Docker image, start it and call `/health` (smoke test); on `main` also push the image to GitHub Container Registry (`ghcr.io/<owner>/<repo>`) using the built-in `GITHUB_TOKEN`. No secrets are stored in the repository.

## Useful queries

Prometheus: `sum by (endpoint) (rate(http_requests_total[1m]))`

Loki (Grafana → Explore → Loki): `{service="app"}` · `{service="app", level="ERROR"}` · `{service="app"} | json | status >= 500`

## Alerts

`prometheus/alerts.yml` defines `AppDown` and `HighServerErrorRate` (visible at http://localhost:9090/alerts).
