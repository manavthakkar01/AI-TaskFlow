# AI TaskFlow – Smart Support Ticket Assistant

A beginner-friendly AI product engineering project. It helps support agents understand customer tickets, assign a category and priority, identify sentiment, and draft a suggested response.

## Features
- Ticket analysis: category, priority, sentiment, short summary and suggested reply.
- Optional Gemini API integration for LLM-generated results.
- Local rule-based fallback, so the app runs without an API key.
- SQLite database to save ticket history.
- CSV upload to analyze multiple tickets and export results.
- Generated replies are drafts and require human review.

## Tech stack
Python, Streamlit, Gemini API (optional), SQLite and Pandas.

## Run on Windows PowerShell
1. Extract the ZIP and open the folder in VS Code.
2. Create and activate a virtual environment:
   ```powershell
   python -m venv venv
   .\\venv\\Scripts\\Activate.ps1
   ```
3. Install packages:
   ```powershell
   pip install -r requirements.txt
   ```
4. Optional Gemini setup:
   - Copy `.env.example` and rename the copy to `.env`.
   - Get a key at https://aistudio.google.com/apikey
   - Add it after `GEMINI_API_KEY=` in `.env`.
   - Never upload `.env` or share your key on GitHub.
5. Run:
   ```powershell
   streamlit run app.py
   ```

Without a key, the app uses local keyword rules. With a valid key and internet access, it attempts Gemini analysis and falls back locally if the API request fails.

## Sample ticket
Subject: Payment failed but money deducted
Message: My money was deducted but my order is not confirmed. Please resolve this urgently.

## Architecture
Browser -> Streamlit UI (`app.py`) -> Ticket service (`taskflow.py`) -> Gemini API or local fallback; ticket records are saved in SQLite (`tickets.db`).

## Interview explanation
"I built AI TaskFlow, a support ticket assistant. A support agent enters a customer's issue, and the application analyzes the text to identify its category, priority and sentiment. It also creates a short summary and a suggested reply. I used Streamlit for the interface, Python for processing, Gemini API for optional LLM-based analysis, and SQLite to store ticket history. I added CSV processing so multiple tickets can be analyzed together. I also kept a fallback mode so the application still works if the AI API is unavailable. Suggested replies are reviewed by a human before being sent."

## Limitations and future improvements
- The fallback classifier uses simple keywords; it is a demo, not a trained ML model.
- AI output can be wrong and should be reviewed.
- Future work: login, role-based access, ticket status workflow, analytics, automatic routing and evaluation on a labeled dataset.
