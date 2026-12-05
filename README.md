# 📊 DataPilot — AI-Powered Data Analytics Dashboard

DataPilot is a Streamlit workspace for uploading, profiling, cleaning, querying, visualizing and exporting datasets. Ask questions in plain English and the app writes read-only SQL, runs it on your data and explains the result.

## Features
- **Uploads:** CSV, Excel (with sheet picker), JSON / JSON Lines (nested data is flattened) and SQLite (with table picker)
- **Overview and profiling:** missing values, duplicates, column types, distributions and per-column detail
- **Cleaning:** detected issues, live preview, one-click apply, one-step undo and reset to the original
- **AI analyst:** your question is turned into SQL, run on the data, and the real result is explained. The SQL used is shown
- **SQL assistant:** read-only `SELECT` / `WITH` queries with a 500-row cap, plus AI-generated SQL from a description
- **Visualization:** bar, line, scatter, histogram, box, pie and correlation heatmap (Plotly, dark theme)
- **Reports:** download CSV, Excel, JSON and a formatted PDF report

## Tech stack
Python · Streamlit · pandas · Plotly · SQLite · ReportLab · Groq / Gemini (OpenAI-compatible APIs)

## Setup (Windows)
1. Open the `DataPilot` folder in VS Code.
2. Create and activate a virtual environment:
   ```powershell
   python -m venv .venv
   .venv\Scripts\activate
   ```
3. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
4. Copy `.env.example` to `.env` and add **one** API key (if both are set, Groq is used). AI features are off without a key; everything else works.
5. Run:
   ```powershell
   streamlit run app.py
   ```

Restart Streamlit after editing `.env`.

## API keys and models
- Groq: create a key in the Groq console. Default model: `openai/gpt-oss-120b`.
- Gemini: create a key in Google AI Studio. Default model: `gemini-2.5-flash`.
- Model names change over time. Run `python check_models.py` to list the models your key can use, then set `GROQ_MODEL` or `GEMINI_MODEL` in `.env`.
- Never commit `.env` or share your keys.

## How the SQL safety works
- Only a single `SELECT` or `WITH` statement is accepted.
- SQLite's authorizer denies every write or schema operation, so even a disguised `DROP` or `DELETE` fails.
- Queries run on a temporary in-memory copy of the loaded data (table name `dataset`), so your file is never modified.
- Results are capped at 500 rows. This applies to AI-written SQL too.

## Project structure
```text
DataPilot/
├── app.py
├── check_models.py          # lists models available to your API key
├── requirements.txt
├── .env.example
├── .streamlit/config.toml   # dark theme
├── assets/style.css
├── config/settings.py
├── modules/                 # one file per page
│   ├── upload.py  overview.py  profiling.py  cleaning.py
│   └── ai_analyst.py  visualization.py  reports.py
├── utils/
│   ├── data_loader.py  data_processor.py
│   ├── sql_engine.py   ai_engine.py  ui.py
├── uploads/
└── exports/
```

## Notes and limitations
- Data lives in memory per browser session. Refreshing the page clears it.
- The AI sees column names, a small sample and summary statistics, not the full dataset. Calculations are done by the SQL it writes.
- Do not expose the app publicly without authentication, rate limiting and data-access controls.

## Screenshots
_Add screenshots of the Overview, Cleaning, AI Analyst and Visualization pages here._