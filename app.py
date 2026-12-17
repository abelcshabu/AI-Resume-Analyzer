from flask import Flask, render_template, request, session, send_file
import fitz
from docx import Document
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import mm
from io import BytesIO
from datetime import datetime
from xml.sax.saxutils import escape
from urllib.parse import quote_plus
import re
import os
import secrets

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(32)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

SKILLS = [
    "python", "java", "c++", "c", "sql", "mysql",
    "html", "css", "javascript", "flask", "django",
    "react", "mongodb", "git", "data structures",
    "algorithms", "machine learning", "deep learning",
    "communication", "problem solving", "teamwork",
    "leadership", "oops", "linux", "php",
    "excel", "power bi", "tableau", "pandas", "numpy",
    "statistics", "data analysis", "node.js", "bootstrap",
    "aws", "docker", "tensorflow"
]

# Predefined job role skill profiles
ROLE_PROFILES = {
    "Python Developer": {
        "skills": ["python", "sql", "git", "flask", "django", "oops", "data structures"],
        "learn": ["python", "sql", "git", "flask", "apis", "testing"]
    },
    "Web Developer": {
        "skills": ["html", "css", "javascript", "react", "node.js", "bootstrap", "git"],
        "learn": ["html", "css", "javascript", "react", "git", "responsive design"]
    },
    "Data Analyst": {
        "skills": ["python", "sql", "excel", "power bi", "tableau", "pandas", "numpy", "statistics", "data analysis"],
        "learn": ["sql", "excel", "power bi", "pandas", "statistics", "data visualization"]
    },
    "Machine Learning Engineer": {
        "skills": ["python", "machine learning", "deep learning", "pandas", "numpy", "statistics", "tensorflow"],
        "learn": ["python", "machine learning", "pandas", "numpy", "statistics", "model evaluation"]
    },
    "Java Developer": {
        "skills": ["java", "oops", "sql", "git", "data structures", "algorithms"],
        "learn": ["java", "oops", "sql", "data structures", "spring boot"]
    },
    "Frontend Developer": {
        "skills": ["html", "css", "javascript", "react", "bootstrap", "git"],
        "learn": ["html", "css", "javascript", "react", "accessibility", "responsive design"]
    },
    "Backend Developer": {
        "skills": ["python", "java", "sql", "mysql", "flask", "django", "node.js", "mongodb", "git"],
        "learn": ["one backend language", "sql", "rest apis", "databases", "authentication", "git"]
    }
}


def extract_text(file):
    filename = file.filename.lower()

    if filename.endswith(".pdf"):
        pdf = fitz.open(stream=file.read(), filetype="pdf")
        text = " ".join(page.get_text() for page in pdf)
        pdf.close()
        return text

    if filename.endswith(".docx"):
        doc = Document(file)
        return " ".join(p.text for p in doc.paragraphs)

    return ""


def find_skills(text):
    text = text.lower()
    found = []

    for skill in SKILLS:
        pattern = r"(?<!\w)" + re.escape(skill) + r"(?!\w)"

        if re.search(pattern, text):
            found.append(skill)

    if "c++" in found and "c" in found:
        found.remove("c")

    return found


def recommend_roles(found_skills):
    found_set = set(found_skills)
    recommendations = []

    for role, profile in ROLE_PROFILES.items():
        required = profile["skills"]

        matched = [
            skill for skill in required
            if skill in found_set
        ]

        if not matched:
            continue

        percentage = round(len(matched) / len(required) * 100)

        missing = [
            skill for skill in profile["learn"]
            if skill not in found_set
        ]

        recommendations.append({
            "name": role,
            "match": percentage,
            "matched": matched,
            "missing": missing
        })

    recommendations.sort(
        key=lambda item: item["match"],
        reverse=True
    )

    return recommendations[:3]


def build_job_search_links(role_recommendations):
    links = []

    for item in role_recommendations:
        role = item["name"]
        query = quote_plus(role + " fresher")

        links.append({
            "role": role,
            "links": [
                {
                    "site": "LinkedIn",
                    "url": f"https://www.linkedin.com/jobs/search/?keywords={query}&location=India"
                },
                {
                    "site": "Naukri",
                    "url": f"https://www.naukri.com/{quote_plus(role.lower().replace(' ', '-'))}-jobs"
                },
                {
                    "site": "Indeed",
                    "url": f"https://in.indeed.com/jobs?q={query}&l=India"
                },
                {
                    "site": "Internshala",
                    "url": f"https://internshala.com/jobs/keywords-{quote_plus(role.lower())}/"
                }
            ]
        })

    return links


@app.route("/", methods=["GET", "POST"])
def home():

    if request.method == "POST":

        file = request.files.get("resume")
        job_description = request.form.get("job_description", "")

        if not file or not file.filename:
            return render_template(
                "index.html",
                error="Please select a resume."
            )

        if not file.filename.lower().endswith((".pdf", ".docx")):
            return render_template(
                "index.html",
                error="Please upload a PDF or DOCX file."
            )

        try:
            resume_text = extract_text(file)

            if not resume_text.strip():
                return render_template(
                    "index.html",
                    error="No readable text found in this file."
                )

            found_skills = find_skills(resume_text)

            score = round(
                len(found_skills) / len(SKILLS) * 100
            )

            missing_skills = [
                skill for skill in SKILLS
                if skill not in found_skills
            ]

            word_count = len(resume_text.split())

            job_match = None
            matching_skills = []
            job_missing_skills = []

            if job_description.strip():

                job_skills = find_skills(job_description)

                if job_skills:

                    matching_skills = [
                        skill for skill in job_skills
                        if skill in found_skills
                    ]

                    job_missing_skills = [
                        skill for skill in job_skills
                        if skill not in found_skills
                    ]

                    job_match = round(
                        len(matching_skills) / len(job_skills) * 100
                    )

            role_recommendations = recommend_roles(found_skills)

            job_search_links = build_job_search_links(
                role_recommendations
            )

            analysis = {
                "filename": file.filename,
                "score": score,
                "word_count": word_count,
                "found_skills": found_skills,
                "missing_skills": missing_skills,
                "job_match": job_match,
                "matching_skills": matching_skills,
                "job_missing_skills": job_missing_skills,
                "role_recommendations": role_recommendations,
                "job_search_links": job_search_links
            }

            session["analysis"] = analysis

            return render_template(
                "index.html",
                result=True,
                **analysis
            )

        except Exception:
            app.logger.exception("Resume analysis failed")
            return render_template(
                "index.html",
                error="Analysis failed. Please check that your file is a valid PDF or DOCX."
            )

    session.pop("analysis", None)

    return render_template("index.html")


@app.route("/download-report")
def download_report():

    data = session.get("analysis")

    if not data:
        return "Please analyze a resume first.", 400

    buffer = BytesIO()

    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        name="ReportTitle",
        parent=styles["Title"],
        textColor=colors.HexColor("#4938a8"),
        fontSize=22,
        spaceAfter=8
    ))

    styles.add(ParagraphStyle(
        name="SectionTitle",
        parent=styles["Heading2"],
        textColor=colors.HexColor("#4938a8"),
        fontSize=13,
        spaceBefore=14,
        spaceAfter=7
    ))

    story = []

    story.append(Paragraph(
        "TALENTSCAN",
        styles["ReportTitle"]
    ))

    story.append(Paragraph(
        "Resume Analysis Report",
        styles["Heading2"]
    ))

    story.append(Paragraph(
        f"Generated: {datetime.now().strftime('%d %B %Y, %I:%M %p')}",
        styles["Normal"]
    ))

    story.append(Spacer(1, 12))
    story.append(HRFlowable(width="100%", color=colors.grey))
    story.append(Spacer(1, 12))

    story.append(Paragraph(
        f"<b>Resume:</b> {escape(data['filename'])}",
        styles["Normal"]
    ))

    story.append(Paragraph(
        f"<b>Word Count:</b> {data['word_count']}",
        styles["Normal"]
    ))

    story.append(Spacer(1, 15))

    story.append(Paragraph(
        f"Basic Skill Coverage: {data['score']}%",
        styles["SectionTitle"]
    ))

    story.append(Paragraph(
        "This percentage represents detected skills compared with "
        "the application's built-in skill list. It is not a resume "
        "quality or hiring score.",
        styles["Normal"]
    ))

    if data["job_match"] is not None:

        story.append(Paragraph(
            f"Job Description Match: {data['job_match']}%",
            styles["SectionTitle"]
        ))

    def add_skill_section(title, skills):
        story.append(Paragraph(title, styles["SectionTitle"]))

        story.append(Paragraph(
            escape(", ".join(skills)) if skills else "None detected.",
            styles["Normal"]
        ))

    add_skill_section("Skills Found", data["found_skills"])
    add_skill_section("Skills to Improve", data["missing_skills"])

    if data["job_match"] is not None:
        add_skill_section(
            "Matching Job Skills",
            data["matching_skills"]
        )

        add_skill_section(
            "Missing Job Skills",
            data["job_missing_skills"]
        )

    story.append(Paragraph(
        "Suggested Job Roles",
        styles["SectionTitle"]
    ))

    for role in data["role_recommendations"]:
        story.append(Paragraph(
            f"<b>{escape(role['name'])}</b> — {role['match']}% profile skill overlap",
            styles["Normal"]
        ))

    story.append(Spacer(1, 15))
    story.append(HRFlowable(width="100%", color=colors.grey))

    story.append(Paragraph(
        "Note: This project uses rule-based keyword matching "
        "and predefined role profiles. It does not use a trained "
        "AI model or make hiring decisions.",
        styles["Italic"]
    ))

    pdf = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm
    )

    pdf.build(story)
    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name="TalentScan_Resume_Report.pdf",
        mimetype="application/pdf"
    )


@app.errorhandler(413)
def file_too_large(error):

    return render_template(
        "index.html",
        error="File is too large. Maximum size is 5 MB."
    ), 413


if __name__ == "__main__":
    app.run(debug=True)