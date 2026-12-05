import requests

from config.settings import (GEMINI_API_KEY, GROQ_API_KEY, GEMINI_MODEL, GROQ_MODEL)

SYSTEM_ANALYST = ("You are DataPilot, a careful data analyst. Use only the supplied dataset context. "
                  "Do not invent results; if the context is not enough, say so. Be concise and use markdown.")
SYSTEM_SQL = ("You are DataPilot's SQL assistant. Write exactly ONE read-only SQLite SELECT query against "
              "the table named dataset. Quote column names with double quotes. Return only the SQL, "
              "inside a ```sql code block, with no explanation.")

NO_KEY_MESSAGE = ("No AI API key configured. Add GROQ_API_KEY or GEMINI_API_KEY to your .env file and restart. "
                  "Profiling, cleaning, SQL and charts work without a key.")


def _endpoint():
    if GROQ_API_KEY:
        return "https://api.groq.com/openai/v1/chat/completions", GROQ_API_KEY, GROQ_MODEL
    if GEMINI_API_KEY:
        return ("https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
                GEMINI_API_KEY, GEMINI_MODEL)
    return None


def ask_ai(prompt, context="", mode="analyst"):
    target = _endpoint()
    if target is None:
        return NO_KEY_MESSAGE
    url, key, model = target
    system = SYSTEM_SQL if mode == "sql" else SYSTEM_ANALYST
    messages = [{"role": "system", "content": system},
                {"role": "user", "content": f"Dataset context:\n{context[:12000]}\n\nRequest:\n{prompt}"}]
    try:
        r = requests.post(url, headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                          json={"model": model, "messages": messages, "temperature": 0.2}, timeout=60)
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]
    except requests.HTTPError as e:
        code = e.response.status_code if e.response is not None else "?"
        detail = ""
        try:
            detail = e.response.json().get("error", {}).get("message", "")
        except Exception:
            pass
        hint = " (check your API key)" if code in (401, 403) else ""
        return f"AI request failed with HTTP {code}{hint}. Model: {model}. {detail}".strip()
    except Exception as e:
        return f"AI request failed: {e}"


def has_key():
    return _endpoint() is not None
