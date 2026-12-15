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

## Still to come

On Day 3 I will add how a change travels from my branch to a reviewed pull
request, a release tag, and a published image.
