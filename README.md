# Recruitment Intelligence System

An AI-powered recruitment support platform designed to help recruiters manage job openings, organize candidate resumes, analyze candidate profiles, and support data-driven hiring decisions.

## Overview

The Recruitment Intelligence System aims to simplify the recruitment process by combining resume analysis, job-specific candidate matching, personality prediction, and explainable AI.

Recruiters can create job openings, manage candidate information, and review candidate rankings through a centralized dashboard.

The proposed system follows a human-centered approach: AI provides insights and recommendations, while the recruiter makes the final hiring decision.

## Key Features

### Currently Developed
- Recruiter Registration and Login
- Recruiter Dashboard
- Job Creation and Management
- Candidate Management
- Candidate Resume Upload API
- Assessment API
- Candidate Status Management
- Job-wise Ranking Interface
- Audit Log API

### Planned AI Features
- Resume Parsing using NLP
- Skill and Experience Extraction
- Job Description Analysis
- ATS Score Calculation
- IPIP-based Personality Assessment
- Big Five (OCEAN) Personality Prediction
- Resume and Personality Trait Comparison
- Explainable AI using SHAP and LIME
- Candidate Comparison and Ranking

## Proposed System Workflow

1. Recruiter registers and logs in.
2. Recruiter creates a job opening.
3. Multiple candidate resumes are associated with the job.
4. The system extracts information from resumes.
5. Job requirements are compared with candidate profiles.
6. Candidates complete an IPIP-based personality assessment.
7. The system predicts Big Five personality traits.
8. Resume-based and personality-based results are combined.
9. Candidates are compared and ranked.
10. The recruiter reviews the results and makes the final decision.

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React.js, Vite |
| Backend | Python, FastAPI |
| Database | SQLite (current implementation) |
| ORM | SQLAlchemy |
| API Testing | Swagger UI |
| Resume NLP | spaCy (planned) |
| Machine Learning | Scikit-learn (planned) |
| Deep Learning | PyTorch, Hugging Face (planned) |
| Explainable AI | SHAP, LIME (planned) |
| Future Database | PostgreSQL |

## System Architecture

```text
          Recruiter
              |
              v
       React Frontend
          (Vite)
              |
              v
       FastAPI Backend
              |
       -----------------
       |       |       |
       v       v       v
    Auth     Jobs   Candidates
       |       |       |
       -----------------
              |
              v
       SQLAlchemy ORM
              |
              v
        SQLite Database

       Planned AI Pipeline
              |
       -------------------
       |        |        |
       v        v        v
     Resume  Personality  Job
     NLP     Prediction  Matching
       |        |        |
       -------------------
              |
              v
       Comparison & Ranking
              |
              v
       Recruiter Decision
```

## Project Structure

```text
recruitment-intelligence-system/
│
├── backend/
│   ├── main.py
│   ├── models.py
│   ├── schemas.py
│   ├── database.py
│   ├── requirements.txt
│   └── recruitment.db
│
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   └── ...
│   ├── package.json
│   └── vite.config.js
│
├── START-BACKEND.bat
└── README.md
```

*Note: The structure above represents the main project files; additional files may be present.*

## Installation and Setup

### Prerequisites

- Python 3.10+
- Node.js and npm
- Git

### 1. Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd recruitment-intelligence-system
```

### 2. Start the Backend

Open a terminal in the project root directory.

```bash
cd backend
python -m venv .venv
```

Activate the virtual environment on Windows:

```bash
.venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Start the FastAPI server:

```bash
python -m uvicorn main:app --reload --port 8000
```

Backend URL:

```text
http://127.0.0.1:8000
```

Swagger API Documentation:

```text
http://127.0.0.1:8000/docs
```

### 3. Start the Frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Frontend URL:

```text
http://127.0.0.1:5173
```

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/auth/register` | Register recruiter |
| POST | `/api/auth/login` | Recruiter login |
| GET | `/api/auth/me` | Get current user |
| GET | `/api/health` | Check backend status |
| GET | `/api/jobs` | Retrieve job openings |
| POST | `/api/jobs` | Create a job |
| GET | `/api/candidates` | Retrieve candidates |
| POST | `/api/candidates` | Create candidate |
| POST | `/api/candidates/upload` | Upload resume |
| GET | `/api/candidates/{candidate_id}` | Get candidate details |
| POST | `/api/candidates/{candidate_id}/assessment` | Submit assessment |
| PATCH | `/api/candidates/{candidate_id}/status` | Update candidate status |
| GET | `/api/dashboard` | Retrieve dashboard data |
| GET | `/api/audit` | Retrieve audit records |
| POST | `/api/demo/seed` | Insert demo data |

## Project Objectives

- Reduce manual effort in candidate screening.
- Support job-specific candidate evaluation.
- Combine resume information with personality assessment.
- Provide understandable and explainable AI insights.
- Help recruiters compare candidate profiles.
- Keep the final hiring decision under human control.

## Future Scope

- Integration of advanced NLP models for resume understanding.
- Big Five personality prediction using machine learning.
- SHAP and LIME-based result explanations.
- PostgreSQL database integration.
- Improved candidate comparison and analytics.
- Support for multiple Indian languages.
- Integration of structured interviews and additional assessments.

## Important Note

This project is under development. The AI-based personality prediction, trait fusion, and explainability modules are part of the proposed development scope and should not be considered completed until implemented and tested.

AI-generated scores are intended to support recruiter review, not to independently determine hiring decisions.

## Academic Project

**Project Title:** Personality Prediction for Employee Hiring Using AI

**Department:** Computer Engineering

**Academic Year:** 2026–2027

**Institute:** Sir Visvesvaraya Institute of Technology, Nashik

**Team ID:** G14

---

Developed as an academic project to explore the application of Artificial Intelligence and Machine Learning in recruitment and candidate evaluation.
