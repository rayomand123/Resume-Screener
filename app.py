import streamlit as st
import pandas as pd
from resume_parser import parse_resume
from screener import screen_resume

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Resume Screener AI",
    page_icon="🔍",
    layout="wide",
)

st.title("🔍 Resume Screener AI")
st.caption("Powered by GPT-4o — paste a job description, upload resumes, get instant match scores.")

st.divider()

# ── Sidebar: Job Description ──────────────────────────────────────────────────
with st.sidebar:
    st.header("📋 Job Description")
    job_description = st.text_area(
        label="Paste the job description here",
        height=400,
        placeholder="e.g. We are looking for a Python developer with experience in FastAPI, PostgreSQL, and AWS...",
    )
    st.caption("Tip: Include required skills, responsibilities, and qualifications for best results.")

# ── Main: File Upload ─────────────────────────────────────────────────────────
uploaded_files = st.file_uploader(
    "Upload resumes (PDF or DOCX)",
    type=["pdf", "docx"],
    accept_multiple_files=True,
)

run_button = st.button("▶ Screen Resumes", type="primary", disabled=not (job_description and uploaded_files))

# ── Helpers ───────────────────────────────────────────────────────────────────

def score_color(score: int) -> str:
    if score >= 85:
        return "green"
    elif score >= 65:
        return "blue"
    elif score >= 40:
        return "orange"
    return "red"


def recommendation_emoji(rec: str) -> str:
    mapping = {
        "Strong Match": "🟢",
        "Good Match": "🔵",
        "Partial Match": "🟠",
        "Poor Match": "🔴",
    }
    return mapping.get(rec, "⚪")


# ── Screening ─────────────────────────────────────────────────────────────────

if run_button:
    results = []
    errors = []

    progress = st.progress(0, text="Starting analysis...")

    for i, uploaded_file in enumerate(uploaded_files):
        progress.progress(
            int((i / len(uploaded_files)) * 100),
            text=f"Analysing {uploaded_file.name}...",
        )

        try:
            resume_text = parse_resume(uploaded_file)
            if not resume_text:
                errors.append((uploaded_file.name, "Could not extract any text from this file."))
                continue

            result = screen_resume(job_description, resume_text)
            result["filename"] = uploaded_file.name
            results.append(result)

        except ValueError as e:
            errors.append((uploaded_file.name, str(e)))
        except Exception as e:
            errors.append((uploaded_file.name, f"Unexpected error: {e}"))

    progress.progress(100, text="Done!")

    # ── Error display ─────────────────────────────────────────────────────────
    for filename, msg in errors:
        st.error(f"**{filename}**: {msg}")

    if not results:
        st.warning("No results to display.")
        st.stop()

    # Sort by score descending
    results.sort(key=lambda r: r["score"], reverse=True)

    st.divider()

    # ── Summary comparison table ──────────────────────────────────────────────
    st.subheader("📊 Candidate Comparison")

    table_data = {
        "Candidate": [r["filename"] for r in results],
        "Score": [r["score"] for r in results],
        "Recommendation": [f"{recommendation_emoji(r['recommendation'])} {r['recommendation']}" for r in results],
        "Top Strength": [r["strengths"][0] if r["strengths"] else "—" for r in results],
        "Key Gap": [r["missing_skills"][0] if r["missing_skills"] else "None" for r in results],
    }

    df = pd.DataFrame(table_data)
    st.dataframe(df, use_container_width=True, hide_index=True)

    st.divider()

    # ── Detailed results per candidate ───────────────────────────────────────
    st.subheader("📄 Detailed Results")

    for result in results:
        color = score_color(result["score"])
        emoji = recommendation_emoji(result["recommendation"])

        with st.expander(
            f"{emoji} **{result['filename']}** — Score: {result['score']}/100 ({result['recommendation']})",
            expanded=(len(results) == 1),
        ):
            col1, col2 = st.columns([1, 2])

            with col1:
                st.metric("Match Score", f"{result['score']} / 100")
                st.markdown(f"**Recommendation:** {emoji} {result['recommendation']}")

            with col2:
                st.markdown("**Summary**")
                st.write(result["summary"])

            col3, col4 = st.columns(2)

            with col3:
                st.markdown("**✅ Strengths**")
                for s in result["strengths"]:
                    st.markdown(f"- {s}")

            with col4:
                st.markdown("**❌ Missing / Gaps**")
                if result["missing_skills"]:
                    for m in result["missing_skills"]:
                        st.markdown(f"- {m}")
                else:
                    st.markdown("_No significant gaps identified._")
