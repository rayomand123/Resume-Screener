import json
import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

_client = None


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key or api_key == "your_openai_api_key_here":
            raise ValueError("OPENAI_API_KEY is not set. Please add your key to the .env file.")
        _client = OpenAI(api_key=api_key)
    return _client


SYSTEM_PROMPT = """You are an expert technical recruiter and resume analyst.
Your task is to evaluate how well a candidate's resume matches a given job description.

Respond ONLY with a valid JSON object in exactly this format:
{
  "score": <integer 0-100>,
  "strengths": [<list of 3-5 short strength strings>],
  "missing_skills": [<list of 0-5 short missing skill/requirement strings>],
  "recommendation": "<one of: Strong Match | Good Match | Partial Match | Poor Match>",
  "summary": "<2-3 sentence overall summary>"
}

Scoring guide:
- 85-100: Strong Match — candidate meets nearly all requirements
- 65-84:  Good Match — candidate meets most key requirements
- 40-64:  Partial Match — candidate meets some requirements but has notable gaps
- 0-39:   Poor Match — candidate is missing most key requirements
"""


def screen_resume(job_description: str, resume_text: str) -> dict:
    """
    Send the job description and resume text to GPT-4o.
    Returns a dict with keys: score, strengths, missing_skills, recommendation, summary.
    Raises an exception if the API call fails or the response is malformed.
    """
    client = _get_client()

    user_message = f"""JOB DESCRIPTION:
{job_description}

---

CANDIDATE RESUME:
{resume_text}
"""

    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
        response_format={"type": "json_object"},
        temperature=0.2,
        max_tokens=800,
    )

    content = response.choices[0].message.content
    result = json.loads(content)

    # Validate required keys
    required_keys = {"score", "strengths", "missing_skills", "recommendation", "summary"}
    missing_keys = required_keys - result.keys()
    if missing_keys:
        raise ValueError(f"AI response missing expected fields: {missing_keys}")

    # Clamp score to 0-100
    result["score"] = max(0, min(100, int(result["score"])))

    return result
