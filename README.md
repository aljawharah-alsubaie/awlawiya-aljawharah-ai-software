# Awlawiya | Ticket Priority Service

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/aljawharah-alsubaie/awlawiya-aljawharah-ai-software/blob/main/notebooks/Awlawiya.ipynb)

A small production-style model service that suggests a priority for a synthetic
support ticket. Built over three days: an API, a container, and a reviewed,
tested release with a published image.

**Developer:** Aljawharah Alsubaie ([@aljawharah-alsubaie](https://github.com/aljawharah-alsubaie))

## Results at a glance

| Day | What I built | Evidence |
|---|---|---|
| 1 | Strict API contract: `200` / `422` / `503` | commit `afeb5e7`, 8 tests passed |
| 2 | Docker image and Compose on `127.0.0.1:8081` | [run #9](https://github.com/aljawharah-alsubaie/awlawiya-aljawharah-ai-software/actions/runs/49224957191), 13 tests passed |
| 3 | CI catches a regression, peer review, release `v1.0.0` | [red run](https://github.com/aljawharah-alsubaie/awlawiya-aljawharah-ai-software/actions/runs/49483716484) → [PR #1](https://github.com/aljawharah-alsubaie/awlawiya-aljawharah-ai-software/pull/1) → [release run](https://github.com/aljawharah-alsubaie/awlawiya-aljawharah-ai-software/actions/runs/49576110615) |

## What this service does

A fictional support team needs a consistent priority suggestion for incoming
tickets. The service receives a synthetic ticket and returns a suggested
priority: `normal` or `high`.

- **Inputs:** `hours_open` (0 to 720, can be fractional), `followups`
  (whole number, 0 to 30), and `service_interrupted` (true or false).
- **Output:** `priority`, a `score` between 0 and 1, and the `model_version`.

The service only suggests a priority; it never reads or changes real tickets.

## Dataset and model

- **Dataset:** 400 synthetic support tickets generated with seed 204. Each
  ticket has `hours_open` (0–72), `followups` (0–8) and `service_interrupted`
  (0 or 1). A ticket is labelled high priority when
  `hours_open/24 + followups/3 + 2 × service_interrupted ≥ 3`. No real tickets
  or personal data were used.
- **Model:** scikit-learn `LogisticRegression` fitted on those 400 tickets,
  then saved as plain JSON: one intercept and three weights.
- **Model file:** `model/priority.json`, version `synthetic-lr-v1`. The service
  computes the score itself, so it needs no ML library at runtime.
- **Training:** the model was supplied with the workshop starter and was not
  retrained during the workshop. The generator script is kept in
  `reference/scripts/train_demo_model.py`.
- **Decision rule:** a score of `0.5` or higher returns `high`. The value is
  the named constant `HIGH_PRIORITY_THRESHOLD` in `app/domain.py` and is
  covered by `test_threshold_boundary`.
- **Score meaning:** the score is a model output, not a calibrated confidence.

## API contract

| Method and route | Meaning |
|---|---|
| `GET /health` | The API process is running. |
| `GET /ready` | The model is loaded; otherwise returns `503`. |
| `POST /v1/predict` | Validate and score a ticket. Invalid input returns `422`. |
| `GET /openapi.json` | Machine-readable description of the contract. |

The request schema is strict: extra fields are rejected, and types are never
converted silently. For example, `"followups": "0"` and `"followups": 0.5`
both return `422`, because a follow-up is a whole event.

Example request:

```json
{"hours_open": 2, "followups": 0, "service_interrupted": false}
```

Observed result in the Day 1 notebook test run (commit `afeb5e7`):

```text
8 passed
200 {'priority': 'normal', 'score': 0.004084, 'model_version': 'synthetic-lr-v1'}
422 invalid followups
503 model unavailable
```

The `422` line comes from a request with `"followups": "0"`. The `503` line
comes from starting the service with a model file that does not exist: the
process stays up (`/health` returns `200`) but reports that it cannot predict.

## Why I split the code into four files

I gave each file one job, so I can change one without breaking the others.

| File | Its only job | What I gain |
|---|---|---|
| `app/main.py` | Talk HTTP: check input, pick the status code | I can test the contract without the model |
| `app/domain.py` | Decide the priority from a score | I can test the 0.5 threshold without a server or a file |
| `app/model_adapter.py` | Read the model file and compute the score | I can swap the model without touching the API |
| `app/settings.py` | Say where the model file is | Moving the model means changing one variable, `MODEL_PATH` |

## When something goes wrong

| Situation | `/health` | `/ready` | `/v1/predict` |
|---|---|---|---|
| Everything fine | `200` | `200` | `200` |
| Model file missing or broken | `200` | `503` | `503` |
| Bad input from the client | `200` | `200` | `422` |

If the model cannot load, the service does not crash. It stays alive and says
clearly that it cannot predict yet.

## Container and Compose (Day 2)

The service runs in a Docker image as a non-root user (`USER 10001`). Docker
Compose starts the API, waits until `/ready` reports the model is loaded, then
runs an HTTP smoke test against the running container.

```text
Your machine              Container
127.0.0.1:8081   ──►   api:8000   (uvicorn)
```

Verified in GitHub Actions on commit `7c2b218`
([run #9](https://github.com/aljawharah-alsubaie/awlawiya-aljawharah-ai-software/actions/runs/49224957191)):

```text
PASS host address=127.0.0.1:8081
PASS OCI title=Awlawiya ticket priority service
```

## Review and release (Day 3)

| Step | Result | Evidence |
|---|---|---|
| CI compile step | Added **Compile Python source** before **Install and test** | commit `22c6105` |
| Controlled regression | `score > 0.5` made `test_threshold_boundary` fail | [red run](https://github.com/aljawharah-alsubaie/awlawiya-aljawharah-ai-software/actions/runs/49483716484) |
| Repair | Restored `>=`: 13 tests, Ruff and mypy pass | [repaired run](https://github.com/aljawharah-alsubaie/awlawiya-aljawharah-ai-software/actions/runs/49484592938) |
| Peer review | reham977: name the hard-coded `0.5`. I added `HIGH_PRIORITY_THRESHOLD` and an assertion that it stays `0.5`. Approved. | [PR #1](https://github.com/aljawharah-alsubaie/awlawiya-aljawharah-ai-software/pull/1), commit `cb13b98` |
| Merge | All checks green, merged into `main` | commit `367dabe` |
| Release | Tag `v1.0.0` on `367dabe` | [release run](https://github.com/aljawharah-alsubaie/awlawiya-aljawharah-ai-software/actions/runs/49576110615) |
| Published image | `ghcr.io/aljawharah-alsubaie/awlawiya-aljawharah-ai-software@sha256:01501c155ecd5ea853fda3f257d4f6c2cd1a60aefab07f914ab48c5ed0d3dd14` | same run |
| Temporary staging | The same digest was pulled, started and passed the HTTP smoke test | same run |

Commits after `v1.0.0` change documentation only, not the service.

## How to rerun the tests

Download the `awlawiya-stage-3` artifact from the
[release run](https://github.com/aljawharah-alsubaie/awlawiya-aljawharah-ai-software/actions/runs/49576110615),
extract it, and run:

```sh
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m ruff check app tests scripts
python -m ruff format --check app tests scripts
python -m mypy app
```

To run the container and the HTTP smoke test locally:

```sh
docker compose up --build --wait api
docker compose run --rm --no-deps smoke
docker compose down -v
```

## Repository structure

```text
awlawiya-aljawharah-ai-software/
├── notebooks/Awlawiya.ipynb      ← the source: all project code lives here
├── .github/workflows/workshop.yml ← CI/CD: test, review gates, publish, staging
├── tools/materialize.py          ← turns the notebook cells into project files
├── reference/                    ← starter copies from the workshop (not edited)
├── README.md
└── ARCHITECTURE.md
```

`app/`, `model/`, `tests/`, `scripts/`, `Dockerfile` and `compose.yaml` are
**generated** from the notebook on every run and shipped in the
`awlawiya-stage-3` artifact. They are not copied into the repository by hand.

## Engineering decision and limitation

- **Decision:** I keep "alive" and "ready" separate. If the model cannot load,
  the service answers `503` from `/ready` and `/v1/predict` instead of
  crashing, so the problem is clear and the container does not restart in a loop.
- **Limitation:** the tests use fixed synthetic tickets, so they prove the
  contract and the threshold rule, not how well the model ranks real tickets.
  Before production it would need evaluation on real, approved data.

## Status

- [x] Day 1: model API with validation and tests
- [x] Day 2: container and Compose verification
- [x] Day 3: regression caught by CI, peer review, release and staging

See [ARCHITECTURE.md](ARCHITECTURE.md) for the request flow and the release path.

## Training-program attribution

This project was completed for the **Software Engineering Practices for AI Systems** course
(ممارسات هندسة البرمجيات لأنظمة الذكاء الاصطناعي), delivered by **SDAIA Academy**
as the three-day Awlawiya workshop. Session: **December 2026**.

Training-program reference: [SDAIA Academy on GitHub](https://github.com/SDAIAAcademy).
