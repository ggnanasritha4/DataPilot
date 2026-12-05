"""Run:  python check_models.py   -> prints the model IDs your API key can use."""
import requests
from config.settings import GROQ_API_KEY, GEMINI_API_KEY, GROQ_MODEL

if GROQ_API_KEY:
    r = requests.get("https://api.groq.com/openai/v1/models",
                     headers={"Authorization": f"Bearer {GROQ_API_KEY}"}, timeout=30)
    print("HTTP", r.status_code)
    if r.ok:
        ids = sorted(m["id"] for m in r.json()["data"])
        print("Currently configured:", GROQ_MODEL)
        print("\n".join(ids))
    else:
        print(r.text[:500])
elif GEMINI_API_KEY:
    r = requests.get("https://generativelanguage.googleapis.com/v1beta/openai/models",
                     headers={"Authorization": f"Bearer {GEMINI_API_KEY}"}, timeout=30)
    print("HTTP", r.status_code)
    print(r.text[:2000])
else:
    print("No API key found in .env")