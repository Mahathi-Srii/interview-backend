from fastapi import FastAPI
from pydantic import BaseModel
import requests
import json
import uuid
from fastapi.middleware.cors import CORSMiddleware
import os
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()

# ✅ CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 🔑 PUT YOUR OPENROUTER KEY
API_KEY = os.getenv("OPENROUTER_API_KEY")

# 📦 SESSION STORAGE
sessions = {}

# -------------------------
# START INTERVIEW (DYNAMIC)
# -------------------------
@app.post("/start")
def start_interview(role: str, difficulty: str):

    session_id = str(uuid.uuid4())

    prompt = f"""
You are an expert technical interviewer.

Generate ONE high-quality {difficulty} interview question for the role: {role}.

Return ONLY the question text.
"""

    response = requests.post(
        "https://openrouter.ai/api/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json"
        },
        json={
            "model": "openai/gpt-3.5-turbo",
            "messages": [{"role": "user", "content": prompt}]
        }
    )

    result = response.json()

    if "choices" not in result:
        return {"error": result}

    question = result["choices"][0]["message"]["content"].strip()

    sessions[session_id] = {
        "role": role,
        "difficulty": difficulty,
        "history": []
    }

    return {
        "session_id": session_id,
        "question": question
    }

# -------------------------
# REQUEST MODEL
# -------------------------
class AnswerRequest(BaseModel):
    session_id: str
    question: str
    answer: str

# -------------------------
# ANSWER + EVALUATION
# -------------------------
@app.post("/answer")
def answer_question(data: AnswerRequest):

    if data.session_id not in sessions:
        return {"error": "Invalid session"}

    prompt = f"""
You are a strict technical interviewer.

Question: {data.question}
Candidate Answer: {data.answer}

Do the following:
1. Give score (0-10)
2. Give clear feedback
3. Provide a technically correct, interview-quality ideal answer
4. Ask a strong follow-up question

Return ONLY JSON:
{{
 "score": number,
 "feedback": "...",
 "ideal_answer": "...",
 "next_question": "..."
}}
"""

    response = requests.post(
        "https://openrouter.ai/api/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json"
        },
        json={
            "model": "openai/gpt-3.5-turbo",
            "messages": [{"role": "user", "content": prompt}]
        }
    )

    result = response.json()

    if "choices" not in result:
        return {"error": result}

    text = result["choices"][0]["message"]["content"]

    # clean + parse JSON
    cleaned = text.replace("```json", "").replace("```", "").strip()

    try:
        parsed = json.loads(cleaned)
    except:
        return {"error": "Parsing failed", "raw": text}

    # store history
    sessions[data.session_id]["history"].append({
        "question": data.question,
        "answer": data.answer,
        "evaluation": parsed
    })

    return parsed

# -------------------------
# HISTORY
# -------------------------
@app.get("/history")
def get_history(session_id: str):
    if session_id not in sessions:
        return {"error": "Invalid session"}

    return sessions[session_id]