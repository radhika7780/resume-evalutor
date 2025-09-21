import streamlit as st
import pdfplumber
from docx import Document
from fuzzywuzzy import fuzz
from io import BytesIO
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
import pandas as pd

# -------------------------------
# Helper function: Extract text
# -------------------------------
def extract_text(file):
    if file.type == "application/pdf":
        with pdfplumber.open(file) as pdf:
            return " ".join(page.extract_text() or "" for page in pdf.pages)
    elif file.type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
        doc = Document(file)
        return " ".join(p.text for p in doc.paragraphs)
    else:
        return ""

# -------------------------------
# Extract Skills (basic keyword list)
# -------------------------------
COMMON_SKILLS = [
    "python", "java", "c++", "javascript", "html", "css", "sql",
    "machine learning", "deep learning", "data analysis", "excel",
    "communication", "leadership", "project management", "cloud",
    "aws", "azure", "gcp", "docker", "kubernetes", "git",
    "react", "node", "django", "flask", "nlp", "pandas", "numpy"
]

def extract_skills(text):
    found = []
    text_lower = text.lower()
    for skill in COMMON_SKILLS:
        if skill in text_lower:
            found.append(skill)
    return list(set(found))

# -------------------------------
# Match Score
# -------------------------------
def calculate_match(resume_text, jd_text):
    return fuzz.token_set_ratio(resume_text, jd_text)

# -------------------------------
# Suggestions
# -------------------------------
def generate_suggestions(matched, missing):
    suggestions = []
    if missing:
        suggestions.append(f"⚡ Add these missing skills: {', '.join(missing)}")
    if len(matched) < 3:
        suggestions.append("⚡ Highlight your top skills more clearly in the resume.")
    if not suggestions:
        suggestions.append("✅ Your resume is well-aligned with the job description!")
    return suggestions

# -------------------------------
# PDF Report Generator
# -------------------------------
def generate_pdf(score, matched_skills, missing_skills, suggestions):
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(200, 770, "Resume Evaluation Report")

    c.setFont("Helvetica", 12)
    c.drawString(50, 730, f"Relevance Score: {score}%")

    c.drawString(50, 700, "Matched Skills:")
    c.drawString(200, 700, ", ".join(matched_skills) if matched_skills else "None")

    c.drawString(50, 670, "Missing Skills:")
    c.drawString(200, 670, ", ".join(missing_skills) if missing_skills else "None")

    c.drawString(50, 640, "Suggestions:")
    y = 620
    for s in suggestions:
        c.drawString(70, y, f"- {s}")
        y -= 20

    c.save()
    buffer.seek(0)
    return buffer

# -------------------------------
# Authentication
# -------------------------------
if "users" not in st.session_state:
    st.session_state.users = {
        "admin": "password123",
        "user": "demo"
    }

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "current_user" not in st.session_state:
    st.session_state.current_user = None

def login_page():
    st.title("🔐 Resume Evaluator - Login")

    choice = st.radio("Select an option", ["Login", "Sign Up"])

    if choice == "Login":
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")

        if st.button("Login"):
            if username in st.session_state.users and st.session_state.users[username] == password:
                st.session_state.logged_in = True
                st.session_state.current_user = username
                st.success("✅ Login successful!")
                st.rerun()
            else:
                st.error("❌ Invalid username or password")

    elif choice == "Sign Up":
        new_user = st.text_input("Choose a Username")
        new_pass = st.text_input("Choose a Password", type="password")
        confirm_pass = st.text_input("Confirm Password", type="password")

        if st.button("Register"):
            if new_user in st.session_state.users:
                st.error("❌ Username already exists. Try another one.")
            elif new_pass != confirm_pass:
                st.error("❌ Passwords do not match.")
            elif len(new_user) < 3 or len(new_pass) < 4:
                st.warning("⚠️ Username must be ≥3 chars and Password ≥4 chars.")
            else:
                st.session_state.users[new_user] = new_pass
                st.success("✅ Registration successful! You can now login.")
                st.info("Go back to Login tab and enter your new credentials.")

# -------------------------------
# Main App (shown after login)
# -------------------------------
def main_app():
    st.sidebar.write(f"👤 Logged in as: **{st.session_state.current_user}**")
    if st.sidebar.button("🚪 Logout"):
        st.session_state.logged_in = False
        st.session_state.current_user = None
        st.rerun()

    st.title("Resume Evaluator 🚀")

    tab1, tab2, tab3, tab4 = st.tabs([
        "🔍 New Evaluation",
        "📜 Past Evaluations",
        "📊 Download CSV",
        "📂 Batch Resume Evaluation"
    ])

    # --- Store history in session state ---
    if "history" not in st.session_state:
        st.session_state.history = []

    # --- New Evaluation Tab ---
    with tab1:
        st.write("Upload your Resume and Job Description to evaluate relevance, skills, and improvements.")

        uploaded_resume = st.file_uploader("📄 Upload Resume (PDF or DOCX)", type=["pdf", "docx"], key="resume")
        uploaded_jd = st.file_uploader("📄 Upload Job Description (PDF or DOCX)", type=["pdf", "docx"], key="jd")

        if uploaded_resume and uploaded_jd:
            resume_text = extract_text(uploaded_resume)
            jd_text = extract_text(uploaded_jd)

            if resume_text and jd_text:
                score = calculate_match(resume_text, jd_text)
                resume_skills = extract_skills(resume_text)
                jd_skills = extract_skills(jd_text)

                matched_skills = [s for s in resume_skills if s in jd_skills]
                missing_skills = [s for s in jd_skills if s not in resume_skills]
                suggestions = generate_suggestions(matched_skills, missing_skills)

                # Show results
                st.subheader("📊 Relevance Score")
                st.progress(score)
                st.write(f"✅ Resume matches JD with *{score}% similarity*")

                st.subheader("🛠 Skill Comparison")
                st.write("✅ Matched Skills:", matched_skills if matched_skills else "None")
                st.write("❌ Missing Skills:", missing_skills if missing_skills else "None")

                st.subheader("💡 Suggestions for Improvement")
                for s in suggestions:
                    st.info(s)

                # Save to history
                st.session_state.history.append({
                    "score": score,
                    "matched": matched_skills,
                    "missing": missing_skills,
                    "suggestions": suggestions
                })

                # PDF Download
                pdf_buffer = generate_pdf(score, matched_skills, missing_skills, suggestions)
                st.download_button(
                    label="📥 Download PDF Report",
                    data=pdf_buffer,
                    file_name="resume_evaluation_report.pdf",
                    mime="application/pdf"
                )
            else:
                st.error("❌ Could not extract text from one of the files.")

    # --- Past Evaluations Tab ---
    with tab2:
        st.write("Here are your past evaluations in this session:")

        if st.session_state.history:
            # Filter Dropdown
            filter_choice = st.selectbox(
                "🔎 Filter by Score",
                ["All", "High (≥75%)", "Medium (50-74%)", "Low (<50%)"]
            )

            # Skill Search Bar
            search_skill = st.text_input("🔎 Search by Skill (e.g., Python, SQL)").lower().strip()

            for i, record in enumerate(st.session_state.history, 1):
                show = False
                if filter_choice == "All":
                    show = True
                elif filter_choice == "High (≥75%)" and record['score'] >= 75:
                    show = True
                elif filter_choice == "Medium (50-74%)" and 50 <= record['score'] < 75:
                    show = True
                elif filter_choice == "Low (<50%)" and record['score'] < 50:
                    show = True

                if search_skill:
                    if (any(search_skill in s.lower() for s in record['matched']) or
                        any(search_skill in s.lower() for s in record['missing'])):
                        pass
                    else:
                        show = False

                if show:
                    st.markdown(f"### Evaluation {i}")
                    st.write(f"📊 Score: {record['score']}%")
                    st.write(f"✅ Matched Skills: {record['matched']}")
                    st.write(f"❌ Missing Skills: {record['missing']}")
                    st.write("💡 Suggestions:")
                    for s in record['suggestions']:
                        st.write(f"- {s}")
                    st.divider()
        else:
            st.info("No past evaluations yet. Run a new evaluation first.")

    # --- CSV Download Tab ---
    with tab3:
        st.write("📥 Download all evaluations as CSV")

        if st.session_state.history:
            df = pd.DataFrame(st.session_state.history)
            st.dataframe(df)

            st.download_button(
                label="📥 Download CSV File",
                data=df.to_csv(index=False).encode("utf-8"),
                file_name="resume_evaluations.csv",
                mime="text/csv"
            )
        else:
            st.info("No evaluations to download yet.")

    # --- Batch Resume Evaluation Tab ---
    with tab4:
        st.write("📂 Upload multiple resumes to evaluate them against a single JD.")

        uploaded_resumes = st.file_uploader(
            "📄 Upload Multiple Resumes (PDF or DOCX)", type=["pdf", "docx"], accept_multiple_files=True
        )
        uploaded_jd_batch = st.file_uploader(
            "📄 Upload Job Description (PDF or DOCX)", type=["pdf", "docx"], key="jd_batch"
        )

        if uploaded_resumes and uploaded_jd_batch:
            jd_text = extract_text(uploaded_jd_batch)
            results = []

            for file in uploaded_resumes:
                resume_text = extract_text(file)
                if resume_text:
                    score = calculate_match(resume_text, jd_text)
                    resume_skills = extract_skills(resume_text)
                    jd_skills = extract_skills(jd_text)

                    matched_skills = [s for s in resume_skills if s in jd_skills]
                    missing_skills = [s for s in jd_skills if s not in resume_skills]
                    suggestions = generate_suggestions(matched_skills, missing_skills)

                    results.append({
                        "Resume": file.name,
                        "Score": score,
                        "Matched Skills": ", ".join(matched_skills),
                        "Missing Skills": ", ".join(missing_skills),
                        "Suggestions": " | ".join(suggestions)
                    })

            if results:
                df_batch = pd.DataFrame(results)
                st.subheader("📊 Batch Results")
                st.dataframe(df_batch)

                # Download CSV
                st.download_button(
                    label="📥 Download Batch CSV",
                    data=df_batch.to_csv(index=False).encode("utf-8"),
                    file_name="batch_resume_evaluations.csv",
                    mime="text/csv"
                )

# -------------------------------
# Entry point
# -------------------------------
if not st.session_state.logged_in:
    login_page()
else:
    main_app()
