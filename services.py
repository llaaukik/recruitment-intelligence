import re
from pathlib import Path
from docx import Document
import fitz

SKILL_VOCAB = [
    "python", "java", "javascript", "typescript", "c++", "c", "sql", "mysql",
    "mongodb", "react", "node.js", "fastapi", "flask", "html", "css",
    "machine learning", "deep learning", "data analysis", "pandas", "numpy",
    "power bi", "excel", "aws", "azure", "git", "docker", "linux",
    "communication", "problem solving", "project management", "tableau",
    "statistics", "etl", "data visualization", "scikit-learn", "spring boot",
    "rest api", "postgresql", "github", "testing", "selenium", "figma"
]


def extract_text(filename: str, content: bytes) -> str:
    ext = Path(filename).suffix.lower()
    if ext == ".pdf":
        with fitz.open(stream=content, filetype="pdf") as doc:
            return "\n".join(page.get_text() for page in doc)
    if ext == ".docx":
        import io
        doc = Document(io.BytesIO(content))
        parts = [p.text for p in doc.paragraphs]
        for table in doc.tables:
            for row in table.rows:
                parts.append(" | ".join(cell.text for cell in row.cells))
        return "\n".join(parts)
    if ext == ".doc":
        raise ValueError("Legacy .doc is not supported. Save it as .docx or PDF.")
    raise ValueError("Only PDF and DOCX files are supported.")


def parse_resume(text: str) -> dict:
    email = re.search(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", text)
    phone = re.search(r"(?:\+?\d[\d\s().-]{8,}\d)", text)
    lines = [x.strip(" |\t-") for x in text.splitlines() if x.strip()]
    name = lines[0][:150] if lines else "Candidate"
    low = text.lower()
    skills = [s for s in SKILL_VOCAB if re.search(r"(?<![\w])" + re.escape(s) + r"(?![\w])", low)]
    exp_matches = re.findall(r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)\s+(?:of\s+)?experience", low)
    experience = max([float(x) for x in exp_matches], default=0.0)
    education_terms = ["bachelor", "b.tech", "b.e.", "master", "m.tech", "mca", "bca", "b.sc", "m.sc", "diploma"]
    education = ", ".join(t.upper() for t in education_terms if t in low)
    return {
        "name": name or "Candidate",
        "email": email.group(0) if email else "",
        "phone": phone.group(0).strip() if phone else "",
        "skills": ", ".join(skills),
        "experience_years": experience,
        "education": education,
    }


def skill_match(candidate_skills: str, required_skills: str) -> float:
    required = {x.strip().lower() for x in required_skills.split(",") if x.strip()}
    if not required:
        return 0.0
    found = {x.strip().lower() for x in candidate_skills.split(",") if x.strip()}
    return round(100 * len(required & found) / len(required), 1)


def ats_score(candidate, job) -> float:
    """Transparent academic heuristic: 80% required-skill coverage + 20% profile completeness."""
    if not job:
        return 0.0
    skill_score = skill_match(candidate.skills or "", job.required_skills or "")
    fields = [candidate.email, candidate.phone, candidate.education, candidate.skills,
              candidate.resume_filename or ("manual profile" if candidate.source == "Manual entry" else "")]
    completeness = 100 * sum(bool(str(value or "").strip()) for value in fields) / len(fields)
    if not (job.required_skills or "").strip():
        return round(completeness, 1)
    return round((skill_score * 0.8) + (completeness * 0.2), 1)


def ranking_score(ats: float, test_score: float | None) -> tuple[float, str]:
    if test_score is None:
        return round(ats, 1), "ATS only · test pending"
    return round((ats * 0.7) + (test_score * 0.3), 1), "70% ATS + 30% test"
