# How my ticket priority service is built

This document explains the design of the service I built in the Awlawiya
workshop: how a request moves through the code, why I kept each part
separate, and what happens when something goes wrong.

## The idea in one sentence

A support ticket comes in, the service checks it, scores it with a small
model, and answers `normal` or `high`, without ever touching a real ticket.

## Following one request

Here is what happens when someone asks for a prediction:

```mermaid
sequenceDiagram
    participant C as Client
    participant M as main.py
    participant D as domain.py
    participant A as model_adapter.py
    C->>M: POST /v1/predict
    M->>M: check the request against the contract
    alt invalid input
        M-->>C: 422
    else model not loaded
        M-->>C: 503
    else valid
        M->>D: predict(ticket)
        D->>A: score(ticket)
        A-->>D: 0.004
        D-->>M: normal, because 0.004 < 0.5
        M-->>C: 200 with priority, score, model_version
    end
```

## Why I split the code into four files

I gave each file one job, so I can change one without breaking the others.

| File | Its only job | What I gain |
|---|---|---|
| `app/main.py` | Talk HTTP: check input, pick the status code | I can test the contract without the model |
| `app/domain.py` | Decide the priority from a score | I can test the 0.5 threshold without a server or a file |
| `app/model_adapter.py` | Read the model file and compute the score | I can swap the model without touching the API |
| `app/settings.py` | Say where the model file is | Moving the model means changing one variable, `MODEL_PATH` |

The best proof of this: my threshold test in `tests/test_core.py` uses a
fake model and never starts FastAPI or Docker.

## When something goes wrong

I treat "running" and "ready" as two different questions:

| Situation | `/health` | `/ready` | `/v1/predict` |
|---|---|---|---|
| Everything fine | `200` | `200` | `200` |
| Model file missing or broken | `200` | `503` | `503` |
| Bad input from the client | `200` | `200` | `422` |

If the model cannot load, I do not let the service crash. It stays alive and
says clearly that it cannot predict yet. A crash would restart again and
again; a clear `503` tells whoever runs it exactly what is wrong.

## Running it in a container

```text
My laptop                  Inside Docker Compose
127.0.0.1:8081   ──────►   api:8000   (non-root user 10001)
                               ▲
                               │ waits for /ready, then calls http://api:8000
                           smoke test
```

- **Two ports, two sides.** `8081` is the door on my machine. `8000` is the
  door inside the container. I changed only the outside one, because the
  smoke test and the healthcheck talk to the inside one.
- **Only my machine.** The port is bound to `127.0.0.1`, so nobody else on
  the network can reach it.
- **Not as root.** The container runs as user `10001`, so if the service were
  ever compromised, it would not have full control of the container.
- **Ready before tested.** Compose starts the smoke test only after `/ready`
  says the model is loaded, so the test never fails just because it was early.

## Where the code really lives

All the code is written inside one notebook, `notebooks/Awlawiya.ipynb`. On
every commit, GitHub Actions uses `tools/materialize.py` to write it out as a
normal project, then installs it, runs the tests, builds the image and checks
it over HTTP. So the notebook is what I edit, and Actions is what proves it
works on a clean machine.

## From a change to a published image

This is the path every change takes before it can reach anyone:

```mermaid
flowchart LR
    A[Edit notebook in Colab] --> B[Commit to workshop/aljawharah]
    B --> C[CI: compile, tests, Ruff, mypy, review gate, Compose]
    C --> D[Pull request + peer review]
    D --> E[Merge into main]
    E --> F[Tag v1.0.0]
    F --> G[Publish image to GHCR by digest]
    G --> H[Temporary staging: pull the same digest and run HTTP checks]
```

- **Fail fast.** The cheapest check runs first: `python -m compileall` stops a
  syntax error in seconds, before installing packages and running tests.
- **The review is a gate, not a comment.** At `STAGE = 3`, CI fails until
  `REVIEW.md` says `Reviewer decision: accept`, so nothing merges without a
  real review.
- **Proven on purpose.** I broke the threshold (`>=` to `>`) once and CI
  stopped it at `test_threshold_boundary` before it could reach `main`.
- **Only `main` can be released.** The publish job checks that the tag points
  to a commit on `main`, that the tag looks like `vX.Y.Z`, and that the
  notebook is at stage 3.
- **A digest, not a name.** A tag like `v1.0.0` could be moved; a digest
  (`@sha256:...`) can never point to different content. Staging pulls the
  exact digest that was published, so what was tested is what was released.

## What is source and what is generated

| Kind | Where | Who changes it |
|---|---|---|
| Source | `notebooks/Awlawiya.ipynb`, `.github/workflows/workshop.yml`, `README.md`, `ARCHITECTURE.md` | Me, through commits |
| Generated | `app/`, `model/`, `tests/`, `scripts/`, `Dockerfile`, `compose.yaml` in the `awlawiya-stage-3` artifact | `tools/materialize.py`, on every run |
| Published | `ghcr.io/aljawharah-alsubaie/awlawiya-aljawharah-ai-software@sha256:01501c15...` | The publish job, only on a release tag |

I never copy the generated files into the repository by hand, so there is only
one place where the code can change.
