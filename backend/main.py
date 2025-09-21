# backend/main.py
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import io
import pdfplumber
from docx import Document
from fuzzywuzzy import fuzz
from typing import List

app = FastAPI(title="Resume Evaluator API")

# Allow calls from anywhere (ok for dev; lock down in production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Basic skill-list (same as frontend)
COMMON_SKILLS = [
    "python", "java", "c++", "javascript", "html", "css", "sql",
    "machine learning", "deep learning", "data analysis", "excel",
    "communication", "leadership", "project management", "cloud",
    "aws", "azure", "gcp", "docker", "kubernetes", "git",
    "react", "node", "django", "flask", "nlp", "pandas", "numpy"
]

def extract_skills(text: str) -> List[str]:
    text_lower = (text or "").lower()
    found = [s for s in COMMON_SKILLS if s in text_lower]
    return list(dict.fromkeys(found))  # unique, preserve order

def _extract_text_from_pdf_bytes(b: bytes) -> str:
    try:
        with pdfplumber.open(io.BytesIO(b)) as pdf:
            pages = [p.extract_text() or "" for p in pdf.pages]
            return " ".join(pages)
    except Exception:
        return ""

def _extract_text_from_docx_bytes(b: bytes) -> str:
    try:
        doc = Document(io.BytesIO(b))
        return " ".join([p.text for p in doc.paragraphs])
    except Exception:
        return ""

async def extract_text_from_upload(uploaded: UploadFile) -> str:
    contents = await uploaded.read()
    filename = (uploaded.filename or "").lower()
    if filename.endswith(".pdf"):
        return _extract_text_from_pdf_bytes(contents)
    elif filename.endswith(".docx"):
        return _extract_text_from_docx_bytes(contents)
    else:
        # try to handle plain text or unknown
        try:
            return contents.decode(errors="ignore")
        except Exception:
            return ""

@app.post("/evaluate")
async def evaluate(resume: UploadFile = File(...), jd: UploadFile = File(...)):
    """
    Accepts two uploaded files: resume and jd (pdf/docx).
    Returns score, matched_skills, missing_skills, suggestions, lengths.
    """
    # extract text
    resume_text = await extract_text_from_upload(resume)
    jd_text = await extract_text_from_upload(jd)

    if not resume_text or not jd_text:
        raise HTTPException(status_code=400, detail="Could not extract text from one or both files.")

    # score using fuzzywuzzy token_set_ratio
    score = fuzz.token_set_ratio(resume_text, jd_text)

    # skill extraction + match
    resume_skills = extract_skills(resume_text)
    jd_skills = extract_skills(jd_text)
    matched = [s for s in resume_skills if s in jd_skills]
    missing = [s for s in jd_skills if s not in resume_skills]

    # suggestions (simple)
    suggestions = []
    if missing:
        suggestions.append(f"Add missing skills: {', '.join(missing)}")
    if len(matched) < 3:
        suggestions.append("Highlight your top skills clearly (use a Skills section).")
    if not suggestions:
        suggestions.append("Resume is well-aligned with JD.")

    return {
        "score": int(score),
        "resume_chars": len(resume_text),
        "jd_chars": len(jd_text),
        "resume_skills": resume_skills,
        "jd_skills": jd_skills,
        "matched_skills": matched,
        "missing_skills": missing,
        "suggestions": suggestions
    }
