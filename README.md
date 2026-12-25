# SpendLens

**Personalized and Explainable Financial Expense Anomaly Detection Using Machine Learning and SHAP**

A B.Tech CSE demonstration and research implementation. The same amount can have different meanings to two people. SpendLens uses each user's prior expenses to prioritize unusual purchases for review. It cannot determine whether a transaction was fraudulent.

![Demo dashboard with simulated data](research/dashboard.png)

## 1. Run the included application on Windows 10 or 11

Install 64-bit Python 3.12 with the Windows Python launcher and VS Code. Internet is needed to install dependencies. Right-click the ZIP, select Extract All and open the folder containing README.md, backend, frontend and research in VS Code. Use Terminal → New Terminal → PowerShell. Do not run inside the ZIP.

### Terminal 1 · API and bundled React application

Start at the project root. No activation script, batch file, Node installation or PostgreSQL service is needed for this demo.

~~~powershell
Set-Location .\backend
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m app.database
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
~~~

Wait for application startup. Open [SpendLens](http://127.0.0.1:8000/) and [Swagger](http://127.0.0.1:8000/docs). Keep the terminal running. Use Ctrl+C to stop. On later runs, open backend in PowerShell and run only the final command. The SQLite database persists at backend/expenses.db. A blank JWT_SECRET creates a fresh random signing secret per process, so sign in again after restart. Use one worker.

### Terminal 2 · optional React development

Install Node.js 22 or 24 with npm. Keep Terminal 1 running and open a second terminal at the project root.

~~~powershell
Set-Location .\frontend
Copy-Item .env.example .env
npm.cmd ci
npm.cmd run dev -- --host 127.0.0.1 --port 5173 --strictPort
~~~

Open [development UI](http://127.0.0.1:5173/). Axios uses port 8000 for development and the page's origin for the packaged build. VITE_API_URL can override this. For a different UI origin update FRONTEND_URL in backend/.env and restart. To replace the bundled UI stop Vite, run npm.cmd run build from frontend and restart Terminal 1. Keep frontend/dist when sharing the Python-only demo.

### Optional PostgreSQL setup

Stop the API. On an installed PostgreSQL service, open SQL Shell (psql) as an administrator connected to postgres. Run these commands, entering a unique password at the prompt.

~~~sql
CREATE ROLE spendlens LOGIN;
\password spendlens
CREATE DATABASE spendlens OWNER spendlens;
~~~

In backend/.env comment out the SQLite URL and enable only the postgresql+psycopg URL. Replace REPLACE_ME with the password, URL-encoding any reserved characters. Generate a persistent signing key if needed with the command below and put its output in JWT_SECRET. Never share this file.

~~~powershell
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
.\.venv\Scripts\python.exe -m app.database
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
~~~

The two databases are independent. Creation adds missing tables, not migrations. Use a fresh database for the demo. Back up any data before changing schemas.

## 2. Five-minute panel walkthrough

1. Create an account with a name, email and password of at least eight characters. Registration signs you in. Explain that account data is separate.
2. Open Import CSV and select backend/datasets/demo.csv, or use Demo CSV to download it. Click Import and analyze **once**. Imports append. Use a new account to repeat the demo.
3. Point out 216 purchases, 90 baseline events, 112 normal predictions and 14 alerts in the tested build. The latest month is the last recorded month and can be incomplete. The total and alert count cards cover all history except where a month is shown.
4. Open Alerts, select Unusual and compare the score with the cutoff. Explain how amount, category ratio and recent activity change the forest path. Orange raises the signal, green lowers it. Mark Expected and show Review history. The model does not learn from this click.
5. Open Analytics for category medians, weekly totals and deviations. Add a purchase dated after the demo history. Find it with Transactions, edit its amount and inspect the refreshed output. No single purchase is guaranteed to trigger an alert. Deleting a purchase also deletes its reviews.
6. Run detection to rebuild the baseline and scores. Open Research to discuss the precision/recall trade-off, public invoice sample and explanation stability. The research report is shared static experiment output, independent of your account.

## 3. Architecture and data model

React 18, React Router, Axios, Tailwind and Recharts provide the interface. FastAPI and Pydantic authenticate and validate requests. SQLAlchemy handles database transactions. Pandas and NumPy compute chronological features. Scikit-learn fits the detectors, SHAP explains the forest, Joblib exports local models and Matplotlib generates research charts.

| Table | Keys and purpose |
|---|---|
| users | Integer ID, unique email, name, Argon2 hash |
| transactions | Integer ID, indexed user FK, date, numeric(14,2) amount, merchant, category, payment, optional location. Composite user/date/ID index |
| spending_profiles | User FK as primary key, JSON aggregates and threshold |
| anomaly_results | Transaction FK as primary key, float score, boolean decision, model and timestamp |
| anomaly_explanations | Transaction FK as primary key and JSON of baseline, factors and text |
| user_feedback | Integer ID, user and transaction FKs, verdict and timestamp. Multiple reviews are retained |
| model_evaluation | Integer ID, experiment JSON and creation timestamp. No personal transactions |

Rows are ordered by date then transaction ID. Same-day order follows insertion order. After each mutation, the service rebuilds the profile and chronological predictions. Corrections to early history can change later scores. Reviews refer to a transaction ID and may reflect an older version after edits. They never enter model fitting. The current scan overwrites prior predictions. UTC timestamps may be shown without an offset under SQLite.

### Source guide

| Location | Contents |
|---|---|
| backend/app | main.py routes, auth.py access, schemas.py validation, database.py tables and creation, services.py profile and scan workflow |
| backend/app/ml | features.py historical features, models.py training and scoring, explain.py Tree SHAP |
| backend | generate.py, public_data.py, evaluate.py, requirements.txt, .env.example |
| backend/datasets | template.csv, demo.csv, synthetic.csv, retail.csv |
| backend/saved_models | Local Joblib exports created at runtime, excluded from delivery |
| backend/tests | test_app.py isolated workflow, input, history and SHAP checks |
| frontend/src | App.jsx routing, account and transaction forms, Insights.jsx analysis screens, shared.jsx API, charts and tables, style.css |
| frontend | index.html, package.json, package-lock.json, Tailwind and PostCSS configs, .env.example and dist production build |
| research | dashboard.png, dataset_description.md, methodology.md, research_paper_outline.md and experiment_results with charts, JSON and CSV |

## 4. Data and model training

CSV requires date, amount, category, merchant and payment. Location is optional. Use UTF-8, YYYY-MM-DD, a positive amount with at most two decimals, no currency symbol and consistent category spelling. An invalid row rejects the whole import. Limit each file to 2 MB and 2,000 purchases. Use template.csv as the example. Only demo.csv and template.csv are import files.

Before the first 90 events the app shows spending summaries without guessing labels. The first 60 train the forest and the next 30 set the personal 95th percentile. Later purchases are scored using historical features. Run detection and the train endpoint recalculate the same split. The API never deserializes saved models. Details, score formulas and research limitations are in [methodology](research/methodology.md).

### Terminal 3 · tests and reproducible research

Open another PowerShell terminal at the root after Python setup.

~~~powershell
Set-Location .\backend
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe generate.py
$env:OMP_NUM_THREADS="1"
$env:OPENBLAS_NUM_THREADS="1"
.\.venv\Scripts\python.exe evaluate.py
~~~

Generation overwrites the simulated CSVs. Evaluation uses the included public invoice extract and synthetic data, then rewrites the main report files. Restart the API to import a changed report. The archived initial.csv predates cyclical month encoding. Read [dataset provenance](research/dataset_description.md) for workbook regeneration. See [paper outline](research/research_paper_outline.md) for draft sections and proposed further work.

## 5. API reference

Register with name, email and password. Login accepts email and password and returns token. In Swagger, select Authorize and paste the token without quotes. For other clients send Authorization with Bearer followed by a space and the token. It expires after four hours. Templates and authentication endpoints are public. Other data endpoints require authentication.

| Method | Route | Purpose |
|---|---|---|
| POST | /auth/register, /auth/login | Create account or sign in |
| GET, PUT | /auth/profile | View identity or update name |
| GET | /transactions | History with optional start, end, category, q, minimum, maximum |
| POST | /transactions | Create using CSV field names as JSON |
| PUT, DELETE | /transactions/{id} | Replace all purchase fields or remove a purchase |
| POST | /transactions/upload | Multipart field file |
| GET | /transactions/template | Add ?demo=true for sample history |
| GET | /analytics/dashboard, /analytics/category-summary, /analytics/monthly-trends | Current user aggregates |
| POST | /ml/train, /ml/detect | Refit, calibrate and refresh predictions |
| GET | /ml/anomalies, /ml/explanation/{transaction_id} | Alerts and individual attributions |
| GET | /ml/model-comparison | Latest imported research run |
| POST | /feedback | JSON transaction_id and verdict Expected, Unexpected or Incorrect detection |
| GET | /feedback/history | Current user's reviews, newest first |

## 6. Troubleshooting and verification

- If py is unavailable, install the launcher or use python after confirming Python 3.12. Use the explicit virtual environment paths above to avoid PowerShell activation restrictions.
- If pip cannot find a wheel, check 64-bit Python 3.12, pip version and internet connection. The first installation downloads scientific packages.
- If the UI is blank, confirm frontend/dist exists and open the HTTP URL instead of double-clicking index.html. For connection errors check /docs, port 8000 and the working directory. Sign in again after restarting the API.
- If there are no alerts, check the record count, ordering and cutoff. Baseline records are deliberately unscored. Use a new account with the complete demo file.
- This is a local educational implementation. Use synthetic records for demonstrations. Database files and exported models are sensitive and are not encrypted by the application. Tokens use session storage. Do not expose the development server publicly. Production use needs access controls on storage, TLS, rate limiting, backup policies, token revocation, migrations and performance testing. Full-history rebuilds are intended for modest datasets.

### Verification checklist

- [x] Installed Python requirements in a clean Python 3.12 environment and built React with Vite.
- [x] Four tests passed on SQLite and on an isolated PostgreSQL 16.2 instance using a test database URL override.
- [x] Generated data, trained the three detectors, executed the six comparisons, checked SHAP additivity and generated plots.
- [x] Chromium exercised registration, demo import, alert review, feedback, analytics, research, profile viewing and purchase add/edit/delete. The dashboard fit a 390-pixel viewport. Both development and bundled interfaces ran.
- [ ] Verify on the intended Windows laptop before the presentation. Testing here used Linux. No human comprehension study, external security audit or live bank integration was performed.

#running commands
cd D:\financial-anomaly-detection\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000

cd D:\financial-anomaly-detection\frontend
npm.cmd run dev -- --host 127.0.0.1 --port 5173 --strictPort