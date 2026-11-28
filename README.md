# SmartFit AI — AI-Powered Smart Workout Recommender

Full-stack fitness recommender: a React/TypeScript app, a FastAPI backend, an
in-memory/Atlas MongoDB layer, and a scikit-learn model trained on a real
11,165-row workout-interaction dataset.

> **Disclaimer:** SmartFit AI provides general fitness information, **not
> medical advice**. BMI is one rough indicator, not a measure of health. Consult
> a qualified healthcare professional before starting a new program.

---

## Table of contents

- [What it does](#what-it-does)
- [Honest modelling note (read this)](#honest-modelling-note-read-this)
- [Architecture](#architecture)
- [Tech stack](#tech-stack)
- [Repository structure](#repository-structure)
- [Quick start (Docker)](#quick-start-docker)
- [Manual setup](#manual-setup)
- [Configuration](#configuration)
- [API reference](#api-reference)
- [Model card](#model-card)
- [Testing](#testing)
- [Deployment](#deployment)
- [Limitations](#limitations)

---

## What it does

- **Onboarding & profiles** — age, gender, height/weight, goal, experience,
  activity level, injury constraints, and medical notes, stored per user.
- **Model-driven recommendations** — predicts which exercise category fits a
  profile, plus a ranked list of *real* exercises drawn from the dataset.
- **Weekly workout plans** — a structured multi-day plan with real exercises,
  sets/reps/rest from a transparent rules layer, and safety filtering that
  removes categories conflicting with a stated injury.
- **History** — saved recommendations and logged workout sessions, scoped to the
  authenticated user.
- **Analytics** — weekly frequency, category breakdown, duration trend, streak,
  and calorie totals *derived only from records you actually logged*.
- **Auth** — email/password (PBKDF2-SHA256), JWT access tokens, and logout token
  revocation.

## Honest modelling note (read this)

The dataset is a **user ⇄ exercise interaction table** (`user_id, persona, age,
fitness_goal, experience_level, injury_constraint, exercise_id, exercise_name,
bodyPart, equipment, target_muscle, rating, ...`), **not** a
`profile → "Recommended Workout"` mapping.

The obvious first idea — train `profile → bodyPart` — **does not work**, and the
project proves it instead of hiding it:

| Model (profile → bodyPart) | Accuracy | F1 (macro) |
| --- | --- | --- |
| Dummy (majority) | **0.213** | 0.035 |
| Random Forest | 0.177 | 0.086 |
| Decision Tree | 0.175 | 0.090 |
| Logistic Regression | 0.058 | 0.056 |

Random Forest **loses to the majority baseline** (χ²(fitness_goal, bodyPart)
p ≈ 0.60; χ²(injury, bodyPart) p ≈ 0.95). There is no learnable profile→category
signal, so that model is **intentionally not deployed**.

Instead the deployed model predicts **exercise preference**:
`P(rating ≥ 4)` for a *(profile, exercise)* pair. Category recommendations are
then produced by scoring the real exercise catalog per body part and
aggregating — genuinely model-driven, profile-specific, and no longer a
hardcoded lookup.

## Architecture

```
┌──────────────────┐      HTTPS/JSON      ┌────────────────────────────┐
│  React + Vite    │  ───────────────▶    │  FastAPI (app.main:app)    │
│  TypeScript SPA  │  ◀───────────────    │  /api/v1/*                │
└──────────────────┘                      └────────────┬───────────────┘
       │ nginx (compose)                              │
       │                                              ├── auth (JWT, PBKDF2)
       │                                              ├── profile / history
       │                                              ├── analytics (real data)
       │                                              └── MLService
       │                                                   │
       │                         ┌─────────────────────────┴──────────────┐
       │                         │  ml/models/ (joblib pipeline + JSON)   │
       │                         │  scikit-learn Pipeline                 │
       │                         └─────────────────────────┬──────────────┘
       │                                                   │
       │                              ┌────────────────────┴───────────────┐
       │                              │ MongoDB (Atlas/local)              │
       │                              │  or in-memory mongomock fallback   │
       │                              └────────────────────────────────────┘
```

## Tech stack

- **Frontend:** React 18, TypeScript, Vite, React Router, React Hook Form + Zod,
  Recharts, Tailwind CSS, Vitest + Testing Library.
- **Backend:** FastAPI, Pydantic v2, python-jose (JWT), passlib (PBKDF2-SHA256),
  PyMongo, Uvicorn.
- **ML:** scikit-learn (`ColumnTransformer` + `RandomForestClassifier`), pandas,
  numpy, joblib.
- **Data:** MongoDB (Atlas or self-hosted) with automatic **mongomock** fallback
  so the app and tests run with zero database setup.

## Repository structure

```
smart-workout-recommender/
├── ml/
│   ├── dataset/smart_workout_raw_dataset.csv   # source of truth
│   ├── src/
│   │   ├── config.py            # paths, constants
│   │   ├── preprocess.py        # cleaning + feature engineering
│   │   ├── inspect_dataset.py   # data-quality report
│   │   ├── train.py             # trains + persists the production model
│   │   └── evaluate.py          # honest, leakage-free evaluation
│   ├── models/                  # generated: pipeline, metadata, catalog
│   └── reports/                 # generated: reports + confusion matrix
├── backend/
│   ├── app/
│   │   ├── main.py              # app factory, CORS, size limit, lifespan
│   │   ├── core/                # config, database, security
│   │   ├── schemas/             # Pydantic request/response models
│   │   ├── services/            # ml_service, recommendation/plan/rules, etc.
│   │   ├── api/routes/          # health, auth, profile, model, recs, workouts
│   │   └── tests/               # pytest suite (41 tests)
│   ├── requirements.txt
│   └── pytest.ini
├── frontend/
│   ├── src/                     # pages, components, contexts, lib, types
│   └── package.json
├── docker-compose.yml
├── .env.example
└── README.md
```

## Quick start (Docker)

Requires Docker Desktop. The `trainer` service builds the model first, then the
API starts against MongoDB, and nginx serves the SPA and proxies `/api`.

```bash
docker compose up --build
```

- Frontend: <http://localhost:5173>
- API docs: <http://localhost:8000/docs>
- Health:   <http://localhost:8000/health>

## Manual setup

### 1. Machine learning

```bash
cd ml
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate
pip install -r requirements.txt

python src/inspect_dataset.py   # data-quality report
python src/train.py             # writes ml/models/*
python src/evaluate.py          # leakage-free evaluation report
```

### 2. Backend API

```bash
cd backend
pip install -r requirements.txt
# optional: copy ../.env.example to ../.env and edit
uvicorn app.main:app --reload
```

Runs at <http://localhost:8000> with interactive docs at `/docs`.

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

Runs at <http://localhost:5173> and proxies `/api` to the backend.

## Configuration

Backend reads environment variables (or a repo-root `.env`). See
[`.env.example`](.env.example).

| Variable | Default | Purpose |
| --- | --- | --- |
| `SECRET_KEY` | dev value | JWT signing key (override in prod) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `1440` | Token lifetime |
| `MONGODB_URI` | *(empty)* | Atlas/local URI; empty → mongomock |
| `MONGODB_DB` | `smartfit` | Database name |
| `USE_MONGOMOCK` | `true` | Force the in-memory backend |
| `MODEL_DIR` | `./ml/models` | Trained artifact directory |
| `CORS_ORIGINS` | localhost:5173 | Allowed browser origins |
| `MAX_REQUEST_BYTES` | `1048576` | Request body limit (1 MiB) |

Frontend: copy `frontend/.env.example` to `frontend/.env`. Leave `VITE_API_URL`
empty to use the dev proxy (or same-origin nginx proxy in Docker).

## API reference

Base path: `/api/v1` (health also at `/health`).

| Method | Path | Auth | Description |
| --- | --- | --- | --- |
| `GET` | `/health` | – | Service + model + DB status |
| `POST` | `/auth/register` | – | Create account, returns JWT |
| `POST` | `/auth/login` | – | Log in, returns JWT |
| `GET` | `/auth/me` | ✔ | Current user |
| `POST` | `/auth/logout` | ✔ | Revoke the presented token |
| `PUT` | `/profile` | ✔ | Create/update fitness profile |
| `GET` | `/profile` | ✔ | Fetch fitness profile |
| `GET` | `/model/info` | – | Model metadata + real metrics |
| `POST` | `/recommendations/predict` | – | Predict a category from a profile |
| `POST` | `/recommendations/plan` | – | Generate a weekly plan |
| `POST` | `/recommendations/history` | ✔ | Save a recommendation |
| `GET` | `/recommendations/history` | ✔ | List saved recommendations |
| `POST` | `/workouts/history` | ✔ | Log a workout session |
| `GET` | `/workouts/history` | ✔ | List logged sessions |
| `GET` | `/analytics/summary` | ✔ | Aggregated analytics from real records |

Example:

```bash
curl -X POST http://localhost:8000/api/v1/recommendations/predict \
  -H "Content-Type: application/json" \
  -d '{"age":32,"fitness_goal":"fat_loss","experience_level":"beginner",
       "injury_constraint":"none","height_cm":180,"weight_kg":82,
       "workout_duration_min":45,"workout_frequency_per_week":4}'
```

## Model card

- **Task:** binary classification — `P(rating ≥ 4)` for a (profile, exercise)
  pair.
- **Target:** `high_rating` (positive class = `rating >= 4`).
- **Features:** `age` (numeric) + `fitness_goal`, `experience_level`,
  `injury_constraint`, `bodyPart`, `equipment`, `target_muscle` (categorical).
- **Samples:** 10,981 after cleaning; positive rate 0.636.
- **Selected model:** `RandomForestClassifier`.

**5-fold GroupKFold (grouped by `user_id`) — generalization to unseen users:**

| Model | Accuracy | Precision (macro) | Recall (macro) | F1 (macro) |
| --- | --- | --- | --- | --- |
| DummyClassifier | 0.636 | 0.318 | 0.500 | 0.389 |
| DecisionTreeClassifier | 0.757 | 0.739 | 0.732 | 0.734 |
| **RandomForestClassifier** | **0.771** | **0.753** | **0.746** | **0.749** |
| LogisticRegression | 0.688 | 0.678 | 0.691 | 0.678 |

**Held-out test set (GroupShuffleSplit 80/20 by `user_id`, n = 2,197):**

- Accuracy **0.776** · Precision (macro) **0.758** · Recall (macro) **0.751** ·
  F1 (macro) **0.754**
- Confusion matrix (rows = true, cols = predicted): `[[524, 271], [221, 1181]]`

Full report, cross-validation tables and the confusion-matrix plot are written
to `ml/reports/` and served live at `GET /api/v1/model/info`.

## Testing

**Backend (41 tests)** — health, model info/inference, honest missing-model
fallback, auth flows, token revocation, profile CRUD, recommendation/session
history, pagination caps, analytics, and per-user data isolation.

```bash
cd backend
python -m pytest
```

**Frontend (6 tests)** — Zod validation schemas and the Login page (client-side
validation + server error handling).

```bash
cd frontend
npm test
```

**ML** — `python src/evaluate.py` refits on the training split only (no
leakage) and prints the tables above.

## Deployment

- **Backend:** any container host / PaaS. Set `SECRET_KEY`, `MONGODB_URI`,
  `ENVIRONMENT=production`, and restrict `CORS_ORIGINS`. Train artifacts must be
  present in `MODEL_DIR`. Uvicorn is served on port `8000`.
- **Frontend:** `npm run build` → deploy `dist/` to static hosting, or use the
  provided nginx image (SPA fallback + `/api` reverse proxy).
- **Docker Compose** is included for a one-command full-stack deployment.

## Limitations

- The dataset is **synthetic**: user profiles are statistically independent of
  body part (see the honest modelling note).
- Recommendations are **general fitness information**, not personalised medical
  prescriptions.
- Confidence values are the model's predicted probability and are **not
  clinically calibrated**.
- "Success" is defined by dataset **ratings**, not real-world training outcomes.
- Analytics never fabricate data: with no logged sessions it returns an empty,
  explicitly-labelled summary.
#   S m a r t - W o r k o u t - R e c o m m e n d a t i o n - s y s t e m  
 #   S m a r t - W o r k o u t - R e c o m m e n d a t i o n - s y s t e m  
 