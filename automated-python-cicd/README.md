# Automated Testing and Deployment Pipeline for a Python Application

A small Flask REST API that demonstrates a practical CI/CD pipeline: Ruff checks code quality, Pytest checks behavior, Docker packages the app, GitHub Actions publishes the image to GitHub Container Registry (GHCR), and (optionally) triggers a Render deployment. It is intentionally an API and repository project, not a frontend application.

## What it does

- `GET /health` returns `{"status":"ok"}`.
- `POST /calculate` accepts JSON containing numeric `a`, numeric `b`, and an `operation` (`add`, `subtract`, `multiply`, or `divide`).
- Invalid JSON, missing fields, wrong types, unsupported operations, and division by zero return readable JSON errors with a 4xx status.

Example request:

```bash
curl -X POST http://localhost:8000/calculate \
  -H 'Content-Type: application/json' \
  -d '{"a": 10, "b": 2, "operation": "divide"}'
```

Expected response: `{"result":5.0}`.

## How the pipeline works

```mermaid
flowchart TD
    A[Push to main or pull request] --> B[Install Python dependencies]
    B --> C[Ruff lint]
    C --> D[Pytest]
    D --> E[Build Docker image]
    E --> F{Push to main?}
    F -- No: pull request --> G[Stop; no secrets or publishing]
    F -- Yes --> H[Publish image to GHCR]
    H --> I{Render deploy hook configured?}
    I -- Yes --> J[Trigger Render service deployment]
    I -- No --> K[Skip deployment; CI and image publish still succeed]
```

A pull request runs checks and builds the image only. It cannot publish or deploy. On a push to `main`, GHCR publishing occurs only after all checks pass. Render deployment also waits for successful publishing. If the Render secret is absent, that step logs that deployment was skipped; no deployment is claimed.

## Repository layout

```text
.
├── .github/workflows/ci-cd.yml  # Checks, GHCR publish, optional Render trigger
├── tests/test_app.py            # API behavior and validation tests
├── app.py                       # Flask API
├── Dockerfile                   # Production-style container using Waitress
├── .dockerignore
├── pyproject.toml               # Ruff and Pytest configuration
├── requirements.txt             # Runtime dependencies
├── requirements-dev.txt         # Runtime + test/lint dependencies
└── render.yaml                  # Optional Render Blueprint configuration
```

## Run locally with Python 3.14

Python 3.14 is fine for trying the app. The CI workflow and Docker image use Python 3.12 for a predictable, widely supported deployment base; you can update that version later if desired.

### Windows PowerShell

```powershell
cd automated-python-cicd
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
ruff check .
pytest -q
python -m flask --app app run --host 0.0.0.0 --port 8000
```

If PowerShell blocks activation, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in that terminal, then activate again.

### macOS/Linux

```bash
cd automated-python-cicd
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
ruff check .
pytest -q
flask --app app run --host 0.0.0.0 --port 8000
```

Open another terminal and test:

```bash
curl http://localhost:8000/health
curl -X POST http://localhost:8000/calculate -H 'Content-Type: application/json' -d '{"a": 8, "b": 4, "operation": "multiply"}'
```

The development Flask server is for local testing only. The container runs the production-oriented Waitress server.

## Run with Docker

From the project root:

```bash
docker build -t automated-python-cicd .
docker run --rm -p 8000:8000 automated-python-cicd
```

Then test `http://localhost:8000/health` and the `curl` POST request above. Stop the container with `Ctrl+C`.

## Put the project on GitHub

1. Extract the ZIP, open the extracted `automated-python-cicd` folder in VS Code, and open a terminal in that folder.
2. Create a **new empty** GitHub repository (do not initialize it with a README if you plan to use the commands below).
3. Set `YOUR-USERNAME/YOUR-REPOSITORY` to your actual repository path, then run:

```bash
git init
git add .
git commit -m "Build Python CI/CD demo"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git
git push -u origin main
```

GitHub may prompt you to sign in through the browser or credential manager. Never put a password or token in the remote URL. In VS Code, the same tasks are available in Source Control, but these commands make the first push steps explicit.

## GitHub Actions and GHCR

The workflow is already at `.github/workflows/ci-cd.yml`. After you push, open the repository's **Actions** tab and inspect the `CI and Deploy` run. First verify Ruff, tests, and Docker build pass.

The workflow uses the automatically provided `GITHUB_TOKEN` with `packages: write` permission to publish `ghcr.io/<owner>/<repository>`; no personal access token is required. GitHub repository settings may have Actions disabled by default, so if the run does not start, visit **Settings → Actions → General** and allow Actions. The package is associated with the repository and commonly starts private. To allow Render or others to pull it, open the package page under your GitHub profile/organization and change its visibility to public, or configure appropriate package read access. Do not make it public if the image contains anything private (this demo has no secrets).

Pull requests from forks do not receive deployment secrets and cannot run publish/deploy jobs. Publishing is restricted to pushes to `main`.

## Optional Render deployment

To deploy, you need a Render account and must configure a Render **Docker web service** from this GitHub repository. One straightforward setup is:

1. In Render choose **New → Blueprint** and connect your GitHub repository. Render reads `render.yaml`; alternatively create a Docker web service manually and set its Dockerfile path to `./Dockerfile`.
2. Confirm the service health check path is `/health`. The included Blueprint sets `autoDeploy: false`, so GitHub Actions is the deployment trigger.
3. In the Render service settings, create/copy its **Deploy Hook** URL.
4. In GitHub open **Settings → Secrets and variables → Actions → New repository secret**. Name it exactly `RENDER_DEPLOY_HOOK_URL` and paste the deploy hook URL as its value. Treat this URL as a password: do not commit it or put it in a README, issue, or screenshot.
5. Push a small commit to `main`. Wait for checks and GHCR publishing, then inspect the Render deploy event and service logs. Visit the service URL plus `/health`.

This configuration has Render build the Dockerfile from the connected repository when the deploy hook fires. GHCR publication is included as a separate image registry deliverable. If you want Render to run the *published GHCR image itself* instead, configure an image-based Render service with that image and suitable registry access; use the deployment mechanism Render exposes for that service type. Do not assume a source-service deploy hook updates an image-based service.

### GitHub secrets

Only one secret is needed for optional automatic Render deployment:

| Secret | Required? | Purpose |
|---|---|---|
| `RENDER_DEPLOY_HOOK_URL` | No, unless you want automatic Render deploys | Lets the workflow request a Render deployment after successful checks and GHCR publishing |

GHCR authentication uses the short-lived `GITHUB_TOKEN` provided by Actions and `packages: write`; do not create or paste a separate registry token for this workflow.

## Test the full pipeline from a fresh repository

1. Run `ruff check .` and `pytest -q` locally; both should pass.
2. Run the Docker build and local container commands above; verify `/health` and `/calculate` respond.
3. Push the project to a new GitHub repository's `main` branch. Confirm the Actions run completes the quality, test, and image-build stages.
4. After successful checks, confirm an image appears in the repository owner's **Packages** page with both `latest` and commit-SHA tags.
5. For a safe pull-request check, create a branch, change a file, push the branch, and open a PR to `main`. Confirm checks run, but no `publish-image` or `deploy-render` job runs.
6. For the end-to-end deployment, configure the Render service and secret as above, merge/push to `main`, confirm a Render deployment starts after GHCR publication, then test the public `/health` endpoint and one `/calculate` request.

## Troubleshooting

- **Ruff fails:** Run `ruff check .` locally and fix the reported file and line before pushing.
- **Tests fail:** Run `pytest -q`; inspect the assertion and response JSON. GitHub marks the job failed and prevents publishing/deploying.
- **Docker build fails:** Check Docker is running, then try `docker build --no-cache -t automated-python-cicd .`.
- **GHCR permission denied:** Check Actions is enabled and that the publish job still has `packages: write`. The workflow's built-in token handles authentication.
- **Render step says skipped:** Add the exact repository secret name `RENDER_DEPLOY_HOOK_URL` and retry with a new push to `main`.
- **Render does not become healthy:** Check Render deploy logs, confirm the Docker service uses `./Dockerfile`, and verify `/health` returns HTTP 200. The application listens on the `PORT` environment variable (default 8000).
- **Image is private:** Make the GHCR package public if your service requires public pulls, or configure registry credentials on the Render service.

## Security notes

Never commit secrets. The deploy hook is sensitive and should be stored only as a GitHub Actions secret. Pull requests only execute checks and a non-publishing Docker build. This project is a learning demo; before using it for important production workloads, add dependency pinning, stronger operational monitoring, and environment-specific deployment controls.
