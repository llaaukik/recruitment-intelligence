from datetime import datetime, timezone, timedelta
import base64
import hashlib
import hmac
import json
import os
import secrets

from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import select, func, inspect, text

from database import Base, engine, get_db
from models import Job, Candidate, Assessment, AuditEvent, User
from schemas import (
    JobCreate, CandidateCreate, AssessmentCreate, StatusUpdate,
    RegisterRequest, LoginRequest, TestScoreUpdate, ScreeningTestSubmit,
)
from services import extract_text, parse_resume, skill_match, ats_score, ranking_score


# Create missing tables and apply a tiny forward-compatible migration for older SQLite files.
Base.metadata.create_all(bind=engine)
with engine.begin() as connection:
    candidate_columns = {column["name"] for column in inspect(engine).get_columns("candidates")}
    if "test_score" not in candidate_columns:
        connection.execute(text("ALTER TABLE candidates ADD COLUMN test_score FLOAT"))

app = FastAPI(title="Recruitment Intelligence API", version="2.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173", "http://127.0.0.1:5173",
        "http://localhost:5174", "http://127.0.0.1:5174",
    ],
    # Vite may select the next free port (5174, 5175, etc.). Only local origins are allowed.
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

AUTH_SECRET = os.getenv("RI_AUTH_SECRET", "local-academic-prototype-secret-change-before-deployment").encode()
TOKEN_LIFETIME_HOURS = 12
PUBLIC_PATHS = {"/api/health", "/api/auth/register", "/api/auth/login"}


# Fixed role-based screening questions for the local academic prototype.
# The answer key is never sent by the GET endpoint.
SCREENING_TESTS = {
    "data": [
        ("Which pandas method identifies missing values?", ["drop_duplicates()", "isna()", "groupby()", "describe()"], 1),
        ("Which SQL clause filters grouped results after GROUP BY?", ["WHERE", "ORDER BY", "HAVING", "LIMIT"], 2),
        ("Which SQL clause groups rows by a column?", ["GROUP BY", "JOIN", "DISTINCT", "UPDATE"], 0),
        ("Which Excel feature quickly summarizes data by categories?", ["Mail Merge", "PivotTable", "Format Painter", "Goal Seek"], 1),
        ("Which JOIN keeps every row from the left table?", ["INNER JOIN", "RIGHT JOIN", "LEFT JOIN", "CROSS JOIN"], 2),
        ("Which pandas function reads a CSV file?", ["read_csv()", "open_csv()", "load_table()", "csv_read()"], 0),
        ("Which DAX expression adds the Amount column?", ["COUNT(Amount)", "SUM(Sales[Amount])", "AVG(Amount)", "ADD(Amount)"], 1),
        ("Which statistic is usually less affected by extreme outliers?", ["Mean", "Median", "Range", "Sum"], 1),
        ("Which chart is usually suitable for comparing sales across categories?", ["Bar chart", "Network graph", "Gauge only", "Scatter map"], 0),
        ("Before analysis, what should be done with duplicate records?", ["Ignore all data", "Duplicate them", "Review and remove unintended duplicates", "Convert all values to text"], 2),
    ],
    "qa": [
        ("What is regression testing?", ["Testing only new screens", "Rechecking existing features after a change", "Measuring internet speed", "Writing requirements"], 1),
        ("What does a test case normally contain?", ["Only a bug title", "Steps, test data and expected result", "Only source code", "A deployment key"], 1),
        ("What is smoke testing used for?", ["Checking basic build stability", "Testing every edge case", "Measuring CPU temperature", "Replacing unit tests"], 0),
        ("Boundary value analysis focuses on:", ["Random colours", "Input limits and values near boundaries", "Only valid usernames", "Network routing"], 1),
        ("What is a defect's severity?", ["Its business impact or technical seriousness", "Who reported it", "The time of day", "The number of screenshots"], 0),
        ("After a developer fixes a bug, a tester should first:", ["Delete the test case", "Retest the reported issue", "Close all open bugs", "Skip verification"], 1),
        ("Black-box testing checks:", ["Internal code structure only", "Behaviour against inputs and expected outputs", "Compiler warnings only", "Database server hardware"], 1),
        ("Which testing level focuses on a small function or component?", ["System testing", "Acceptance testing", "Unit testing", "Load testing"], 2),
        ("A good bug report should include:", ["Steps to reproduce and actual vs expected result", "Only the tester's opinion", "A password", "No environment details"], 0),
        ("What is exploratory testing?", ["Testing without learning", "Simultaneous learning, test design and execution", "Only automated testing", "A type of backup"], 1),
    ],
    "software": [
        ("Which Python data type stores an ordered, changeable collection?", ["tuple", "list", "str", "bool"], 1),
        ("Which OOP concept bundles data and methods together?", ["Encapsulation", "Compilation", "Iteration", "Recursion"], 0),
        ("Which HTTP method is commonly used to retrieve a resource?", ["POST", "PATCH", "GET", "DELETE"], 2),
        ("What is the main purpose of a primary key?", ["To style a table", "To uniquely identify a row", "To sort files", "To encrypt a password"], 1),
        ("Which Git command records staged changes in local history?", ["git push", "git clone", "git commit", "git pull"], 2),
        ("Which data structure follows First In, First Out?", ["Stack", "Queue", "Tree", "Set"], 1),
        ("What does an API define?", ["A way for software components to communicate", "A monitor resolution", "A database backup format", "A CSS selector"], 0),
        ("Which SQL command retrieves rows?", ["SELECT", "INSERT", "ALTER", "DROP"], 0),
        ("What is an exception handler commonly used for?", ["Handling runtime errors", "Increasing screen brightness", "Creating a database index", "Renaming a folder"], 0),
        ("Why are automated tests useful?", ["They replace all review", "They repeatedly verify expected behaviour", "They guarantee zero bugs", "They remove the need for requirements"], 1),
    ],
}


def test_bank_for_job(job: Job):
    title = (job.title or "").lower()
    if "data" in title or "analyst" in title or "business intelligence" in title:
        key = "data"
        label = "Data Analyst Skills Screening"
    elif "qa" in title or "quality" in title or "test engineer" in title:
        key = "qa"
        label = "QA Skills Screening"
    else:
        key = "software"
        label = "Software Fundamentals Screening"
    return key, label, SCREENING_TESTS[key]


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 240000)
    return base64.urlsafe_b64encode(salt).decode() + "." + base64.urlsafe_b64encode(digest).decode()


def verify_password(password: str, stored: str) -> bool:
    try:
        salt_text, digest_text = stored.split(".", 1)
        salt = base64.urlsafe_b64decode(salt_text.encode())
        expected = base64.urlsafe_b64decode(digest_text.encode())
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 240000)
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def create_token(user: User) -> str:
    payload = {
        "sub": user.id,
        "email": user.email,
        "exp": int((datetime.now(timezone.utc) + timedelta(hours=TOKEN_LIFETIME_HOURS)).timestamp()),
    }
    body = base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode()).decode().rstrip("=")
    signature = hmac.new(AUTH_SECRET, body.encode(), hashlib.sha256).hexdigest()
    return body + "." + signature


def read_token(token: str):
    try:
        body, signature = token.split(".", 1)
        expected = hmac.new(AUTH_SECRET, body.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature, expected):
            return None
        payload = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
        if payload.get("exp", 0) < int(datetime.now(timezone.utc).timestamp()):
            return None
        return payload
    except Exception:
        return None


@app.middleware("http")
async def require_api_login(request: Request, call_next):
    path = request.url.path
    if request.method == "OPTIONS" or not path.startswith("/api/") or path in PUBLIC_PATHS:
        return await call_next(request)
    header = request.headers.get("Authorization", "")
    token = header[7:] if header.lower().startswith("bearer ") else ""
    payload = read_token(token)
    if not payload:
        return JSONResponse(status_code=401, content={"detail": "Please sign in to continue."})
    request.state.user_id = payload["sub"]
    return await call_next(request)


def log(db: Session, action: str, detail: str):
    db.add(AuditEvent(action=action, detail=detail, created_at=datetime.now(timezone.utc).isoformat()))
    db.commit()


def user_out(user: User):
    return {"id": user.id, "name": user.name, "email": user.email, "role": user.role}


def candidate_out(candidate: Candidate, db: Session):
    job = db.get(Job, candidate.job_id) if candidate.job_id else None
    assessment = candidate.assessment
    skill_score = skill_match(candidate.skills or "", job.required_skills or "") if job else None
    ats = ats_score(candidate, job) if job else None
    combined, score_basis = ranking_score(ats or 0, candidate.test_score) if job else (None, "Assign a job to calculate")
    return {
        "id": candidate.id,
        "name": candidate.name,
        "email": candidate.email,
        "phone": candidate.phone,
        "education": candidate.education,
        "experience_years": candidate.experience_years,
        "skills": candidate.skills,
        "resume_filename": candidate.resume_filename,
        "source": candidate.source,
        "status": candidate.status,
        "job_id": candidate.job_id,
        "job_title": job.title if job else "Not assigned",
        "skill_match": skill_score,
        "ats_score": ats,
        "test_score": candidate.test_score,
        "combined_score": combined,
        "score_basis": score_basis,
        "assessment": ({
            "openness": assessment.openness,
            "conscientiousness": assessment.conscientiousness,
            "extraversion": assessment.extraversion,
            "agreeableness": assessment.agreeableness,
            "emotional_stability": assessment.emotional_stability,
        } if assessment else None),
    }


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "Recruitment Intelligence API", "version": "2.0.0"}


@app.post("/api/auth/register")
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    if "@" not in email or "." not in email.rsplit("@", 1)[-1]:
        raise HTTPException(400, "Enter a valid email address.")
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "An account with this email already exists. Please sign in.")
    user = User(name=payload.name.strip(), email=email, password_hash=hash_password(payload.password), role="Recruiter Admin")
    db.add(user)
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(500, "Could not create the account. Please try again.")
    db.refresh(user)
    log(db, "Workspace account created", user.email)
    return {"access_token": create_token(user), "token_type": "bearer", "user": user_out(user)}


@app.post("/api/auth/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.scalar(select(User).where(User.email == email))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(401, "Incorrect email or password.")
    return {"access_token": create_token(user), "token_type": "bearer", "user": user_out(user)}


@app.get("/api/auth/me")
def current_user(request: Request, db: Session = Depends(get_db)):
    user = db.get(User, request.state.user_id)
    if not user:
        raise HTTPException(401, "Account not found. Please sign in again.")
    return user_out(user)


@app.get("/api/jobs")
def list_jobs(db: Session = Depends(get_db)):
    rows = db.scalars(select(Job).order_by(Job.id.desc())).all()
    return [{
        "id": job.id, "title": job.title, "department": job.department,
        "description": job.description, "required_skills": job.required_skills,
        "status": job.status, "candidate_count": len(job.candidates),
    } for job in rows]


@app.post("/api/jobs")
def create_job(payload: JobCreate, db: Session = Depends(get_db)):
    job = Job(**payload.model_dump())
    db.add(job)
    db.commit()
    db.refresh(job)
    log(db, "Job created", job.title)
    return {"id": job.id, "title": job.title}


@app.get("/api/jobs/{job_id}/ranking")
def job_ranking(job_id: int, db: Session = Depends(get_db)):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    candidates = db.scalars(select(Candidate).where(Candidate.job_id == job_id)).all()
    ranked = []
    for candidate in candidates:
        ats = ats_score(candidate, job)
        combined, basis = ranking_score(ats, candidate.test_score)
        ranked.append({
            "id": candidate.id, "name": candidate.name, "email": candidate.email,
            "skills": candidate.skills, "experience_years": candidate.experience_years,
            "resume_filename": candidate.resume_filename, "status": candidate.status,
            "ats_score": ats, "test_score": candidate.test_score,
            "ranking_score": combined, "score_basis": basis,
        })
    ranked.sort(key=lambda row: (row["ranking_score"], row["ats_score"]), reverse=True)
    for index, row in enumerate(ranked, start=1):
        row["rank"] = index
    return {
        "job": {"id": job.id, "title": job.title, "department": job.department,
                "required_skills": job.required_skills},
        "candidate_count": len(ranked),
        "ranking_method": "When test score is available: 70% ATS + 30% screening test. Until then: ATS score.",
        "candidates": ranked,
    }


@app.get("/api/jobs/{job_id}/screening-test")
def get_screening_test(job_id: int, db: Session = Depends(get_db)):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    _, label, questions = test_bank_for_job(job)
    return {
        "job_id": job.id,
        "job_title": job.title,
        "test_title": label,
        "duration_minutes": 15,
        "questions": [
            {"id": index + 1, "question": question, "options": options}
            for index, (question, options, _answer) in enumerate(questions)
        ],
    }


@app.get("/api/candidates")
def list_candidates(db: Session = Depends(get_db)):
    rows = db.scalars(select(Candidate).order_by(Candidate.id.desc())).all()
    return [candidate_out(candidate, db) for candidate in rows]


@app.get("/api/candidates/{candidate_id}")
def get_candidate(candidate_id: int, db: Session = Depends(get_db)):
    candidate = db.get(Candidate, candidate_id)
    if not candidate:
        raise HTTPException(404, "Candidate not found")
    return candidate_out(candidate, db)


@app.post("/api/candidates")
def create_candidate(payload: CandidateCreate, db: Session = Depends(get_db)):
    if payload.job_id and not db.get(Job, payload.job_id):
        raise HTTPException(404, "Job not found")
    candidate = Candidate(**payload.model_dump())
    db.add(candidate)
    db.commit()
    db.refresh(candidate)
    log(db, "Candidate added", candidate.name)
    return candidate_out(candidate, db)


@app.post("/api/candidates/upload")
async def upload_resume(
    file: UploadFile = File(...),
    job_id: int | None = Form(None),
    db: Session = Depends(get_db),
):
    filename = file.filename or "resume"
    if filename.lower().endswith((".exe", ".zip")):
        raise HTTPException(400, "Unsupported file type")
    content = await file.read()
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(413, "Maximum file size is 5 MB")
    try:
        resume_text = extract_text(filename, content)
        parsed = parse_resume(resume_text)
    except Exception as exc:
        raise HTTPException(400, str(exc))
    if job_id and not db.get(Job, job_id):
        raise HTTPException(404, "Job not found")
    if not parsed["name"] or parsed["name"] == "Candidate":
        parsed["name"] = filename.rsplit(".", 1)[0][:150]
    candidate = Candidate(
        **parsed, resume_filename=filename, resume_text=resume_text,
        source="Resume upload", job_id=job_id, test_score=None,
    )
    db.add(candidate)
    db.commit()
    db.refresh(candidate)
    log(db, "Resume uploaded and parsed", f"{filename} → {candidate.name}")
    return candidate_out(candidate, db)


@app.patch("/api/candidates/{candidate_id}/test-score")
def update_test_score(candidate_id: int, payload: TestScoreUpdate, db: Session = Depends(get_db)):
    candidate = db.get(Candidate, candidate_id)
    if not candidate:
        raise HTTPException(404, "Candidate not found")
    candidate.test_score = payload.test_score
    db.commit()
    log(db, "Screening test score updated", f"{candidate.name}: {payload.test_score if payload.test_score is not None else 'Pending'}")
    return candidate_out(candidate, db)


@app.post("/api/candidates/{candidate_id}/screening-test")
def submit_screening_test(candidate_id: int, payload: ScreeningTestSubmit, db: Session = Depends(get_db)):
    candidate = db.get(Candidate, candidate_id)
    if not candidate:
        raise HTTPException(404, "Candidate not found")
    if not candidate.job_id:
        raise HTTPException(400, "Assign this candidate to a job before starting the screening test.")
    job = db.get(Job, candidate.job_id)
    _, label, questions = test_bank_for_job(job)
    if len(payload.answers) != len(questions) or any(answer < 0 or answer >= 4 for answer in payload.answers):
        raise HTTPException(400, "Submit one valid option for every question.")
    correct = sum(1 for submitted, question in zip(payload.answers, questions) if submitted == question[2])
    score = round(correct * 100 / len(questions), 1)
    candidate.test_score = score
    db.commit()
    log(db, "Role-based screening test submitted", f"{candidate.name}: {label} — {score}%")
    return {"candidate_id": candidate.id, "test_title": label, "correct_answers": correct,
            "total_questions": len(questions), "test_score": score,
            "message": "Screening test score saved and job ranking updated."}


@app.post("/api/candidates/{candidate_id}/assessment")
def save_assessment(candidate_id: int, payload: AssessmentCreate, db: Session = Depends(get_db)):
    candidate = db.get(Candidate, candidate_id)
    if not candidate:
        raise HTTPException(404, "Candidate not found")
    answers = payload.answers
    if any(value < 1 or value > 5 for value in answers):
        raise HTTPException(400, "Answers must be between 1 and 5")
    reverse = lambda value: 6 - value
    scores = {
        "openness": round((answers[0] + reverse(answers[1])) / 2, 1),
        "conscientiousness": round((answers[2] + reverse(answers[3])) / 2, 1),
        "extraversion": round((answers[4] + reverse(answers[5])) / 2, 1),
        "agreeableness": round((answers[6] + reverse(answers[7])) / 2, 1),
        "emotional_stability": round((answers[8] + reverse(answers[9])) / 2, 1),
    }
    old = candidate.assessment
    if old:
        for key, value in scores.items():
            setattr(old, key, value)
    else:
        db.add(Assessment(candidate_id=candidate.id, **scores))
    candidate.status = "Assessment completed"
    db.commit()
    log(db, "Personality questionnaire submitted", candidate.name)
    return {"scores": scores, "note": "Illustrative self-report questionnaire only; not a validated hiring or aptitude test. It is not used in candidate ranking."}


@app.patch("/api/candidates/{candidate_id}/status")
def update_status(candidate_id: int, payload: StatusUpdate, db: Session = Depends(get_db)):
    candidate = db.get(Candidate, candidate_id)
    if not candidate:
        raise HTTPException(404, "Candidate not found")
    allowed = {"New", "In review", "Shortlisted", "On hold", "Rejected", "Assessment completed"}
    if payload.status not in allowed:
        raise HTTPException(400, "Invalid status")
    candidate.status = payload.status
    db.commit()
    log(db, "Candidate status updated", f"{candidate.name}: {payload.status}")
    return {"status": candidate.status}


@app.get("/api/dashboard")
def dashboard(db: Session = Depends(get_db)):
    total = db.scalar(select(func.count(Candidate.id))) or 0
    active_jobs = db.scalar(select(func.count(Job.id)).where(Job.status == "Active")) or 0
    review = db.scalar(select(func.count(Candidate.id)).where(Candidate.status.in_(["New", "In review"]))) or 0
    assessed = db.scalar(select(func.count(Assessment.id))) or 0
    tested = db.scalar(select(func.count(Candidate.id)).where(Candidate.test_score.is_not(None))) or 0
    return {
        "active_jobs": active_jobs, "total_candidates": total,
        "awaiting_review": review, "assessments_completed": assessed,
        "screening_tests_scored": tested,
    }


@app.get("/api/audit")
def audit(db: Session = Depends(get_db)):
    rows = db.scalars(select(AuditEvent).order_by(AuditEvent.id.desc()).limit(50)).all()
    return [{"id": row.id, "action": row.action, "detail": row.detail, "created_at": row.created_at} for row in rows]


@app.post("/api/demo/seed")
def seed_demo(db: Session = Depends(get_db)):
    if db.scalar(select(func.count(Job.id))):
        return {"message": "Job openings already exist"}
    jobs = [
        Job(title="Data Analyst", department="Data & Analytics", required_skills="python,sql,excel,pandas,power bi", description="Analyze datasets, build dashboards and communicate insights."),
        Job(title="Software Engineer", department="Engineering", required_skills="python,java,sql,git,react", description="Build and maintain software products."),
        Job(title="QA Engineer", department="Quality Assurance", required_skills="testing,sql,python,problem solving", description="Validate product quality and report defects."),
    ]
    db.add_all(jobs)
    db.commit()
    log(db, "Demo data initialized", "3 sample job openings")
    return {"message": "3 sample job openings created"}
