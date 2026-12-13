# Awlawiya | Ticket Priority Service

A small production-style model service built during the Awlawiya AI Software
Engineering Workshop.

## What this service does

A fictional support team needs a consistent priority suggestion for incoming
tickets. The service receives a synthetic ticket and returns a suggested
priority: `normal` or `high`.

- **Inputs:** `hours_open` (0 to 720, can be fractional), `followups`
  (whole number, 0 to 30), and `service_interrupted` (true or false).
- **Output:** `priority`, a `score` between 0 and 1, and the `model_version`.

The score comes from a small logistic model fitted on synthetic data. It is not
a calibrated confidence. The service only suggests a priority; it never reads
or changes real tickets.

## API contract

| Method and route | Meaning |
|---|---|
| `GET /health` | The API process is running. |
| `GET /ready` | The model is loaded; otherwise returns `503`. |
| `POST /v1/predict` | Validate and score a ticket. Invalid input returns `422`. |

The request schema is strict: extra fields are rejected, and types are never
converted silently. For example, `"followups": "0"` and `"followups": 0.5`
both return `422`, because a follow-up is a whole event.

Example request:

```json
{"hours_open": 2, "followups": 0, "service_interrupted": false}
```

Observed result in the Day 1 notebook test run (commit PASTE_COMMIT_SHA_HERE):

```text
8 passed
200 {'priority': 'normal', 'score': 0.004084, 'model_version': 'synthetic-lr-v1'}
422 invalid followups
503 model unavailable
```

The `422` line comes from a request with `"followups": "0"`. The `503` line comes
from starting the service with a model file that does not exist: the process
stays up (`/health` returns `200`) but reports that it cannot predict yet.

## Status

- [x] Day 1: model API with validation and tests
- [ ] Day 2: container and Compose verification
- [ ] Day 3: pull request review and release

## Architecture and evidence

Links will be added as the workshop progresses.
