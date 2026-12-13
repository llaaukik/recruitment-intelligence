# Recruitment Intelligence System

A local academic recruitment decision-support prototype built with React, Vite, FastAPI, SQLAlchemy and SQLite.

## Included features

- Recruiter registration and login with PBKDF2 password hashing and 12-hour signed access tokens.
- Recruiter name, email and role shown in the workspace header, sidebar and Settings.
- Logout from the header or Settings, returning to the login page.
- Job opening creation and job-specific candidate pools. Multiple resumes can be uploaded against the same job.
- PDF and DOCX resume text extraction with basic keyword/experience/education parsing.
- Job-specific ATS heuristic score: 80% required-skill coverage + 20% profile completeness.
- Built-in 10-question role-based MCQ screening test for Data Analyst, QA Engineer and general Software roles; score is calculated and saved automatically. Recruiters can also enter an externally administered score manually.
- Job-wise ranking: 70% ATS + 30% screening test when a test score exists; otherwise provisional ranking by ATS score until the candidate completes the test.
- Candidate details, review status, dashboard statistics and audit trail.
- SQLite database stored at `backend/recruitment.db`.

## Important scoring note

This is a transparent academic heuristic, not a commercial ATS, validated assessment, or scientifically validated hiring model. Resume parsing can miss information. Verify all extracted details. Screening-test scores should come from a consistent job-related test. The illustrative Big Five questionnaire is kept separate and is not used in ATS scores or candidate ranking. The built-in screening quiz is a small academic demonstration question bank, not a validated professional examination. Recruiters must review evidence and make final decisions.

## Requirements

- Python 3.10 or newer
- Node.js 18 or newer (Node 20 LTS or newer recommended)
- npm

## Windows setup

Open the `recruitment-intelligence-system` folder in VS Code. On Windows, you can also double-click `START-BACKEND.bat` and `START-FRONTEND.bat` in separate windows.

### Backend — Terminal 1

```powershell
cd backend
py -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m uvicorn main:app --reload --port 8000
```

Keep this terminal open. API health: <http://127.0.0.1:8000/api/health> and API docs: <http://127.0.0.1:8000/docs>.

### Frontend — Terminal 2

Open a second terminal in the project root:

```powershell
cd frontend
npm install
npm run dev
```

Open the exact `Local` URL printed by Vite. Vite may use port 5173 or the next available port. The backend CORS configuration accepts local `localhost` and `127.0.0.1` origins across development ports.

## First login

1. Open the Vite frontend URL.
2. Select **Create an account**.
3. Enter your name, email and a password of at least 8 characters.
4. The first recruiter account is saved in `backend/recruitment.db` and signed in automatically.
5. Log out from the header or Settings. Sign in again with the registered email and password.

There is no default username or password.

## Recommended workflow

1. Create a job, e.g. Data Analyst, and enter comma-separated required skills such as `python, sql, excel, pandas, power bi`.
2. Open Add Candidate → Upload resume. Select that job for every resume belonging to the same opening. Each uploaded resume is stored as a separate candidate and linked to that job.
3. Open a candidate profile and select **Start skill test**. The app shows a 10-question test based on the role (Data Analyst, QA or Software Fundamentals). The submitted score is calculated automatically and saved.
4. Open Jobs & openings → View ranking to see all resumes for that job ordered by the current ranking score.
5. If an external test was used instead, the recruiter can enter its score on the candidate profile. Update each candidate's status after human review.

## Database

SQLite is used by default; MySQL Workbench is not required. The database is created automatically at `backend/recruitment.db`. Existing SQLite databases are retained. On startup, the backend adds the `test_score` column to an older candidates table if it is missing.

## Troubleshooting

- If `/` on port 8000 shows `{"detail":"Not Found"}`, that is expected. Use `/api/health` or `/docs`.
- If Vite reports that another process is using 5173, open the alternative local URL it prints (often 5174). CORS supports local Vite ports.
- If `vite` is not recognized, run `npm install` inside `frontend` before `npm run dev`.
- If a module is missing in Python, activate `backend/.venv` and run `pip install -r requirements.txt`.
- If a port is already in use, stop the earlier server with `Ctrl+C` or use a free port.

## Project structure

```text
recruitment-intelligence-system/
├── backend/
│   ├── main.py
│   ├── database.py
│   ├── models.py
│   ├── schemas.py
│   ├── services.py
│   └── requirements.txt
├── frontend/
│   ├── .env
│   ├── index.html
│   ├── package.json
│   └── src/
│       ├── App.jsx
│       ├── main.jsx
│       └── styles.css
├── README.md
├── START-WINDOWS.txt
├── START-BACKEND.bat
└── START-FRONTEND.bat
```

For real deployment, use a managed identity provider, secrets manager, HTTPS, rate limiting, database migrations, audit controls, file malware scanning and privacy/legal review. The included token mechanism is intended only for a local classroom prototype.
