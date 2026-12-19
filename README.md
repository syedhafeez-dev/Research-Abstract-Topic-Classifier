# Research Abstract Topic Classifier

## Problem
Researchers need a simple way to organise research-paper abstracts by topic and prepare a short literature-survey paragraph based only on the uploaded papers.

## Dataset
`data/paper_abstracts.csv` contains 60 synthetic demonstration records. These are sample records for testing the application, not a real bibliography. A CSV upload must contain: `paper_id`, `title`, `year`, `venue`, `abstract`, `keywords`.

## What the application does
1. Uploads and validates the CSV.
2. Uses pandas to calculate paper counts by year and venue.
3. Sends one abstract at a time to Groq for 1–3 tags from the allowed taxonomy and an exactly 40-word summary.
4. Checks the AI output; invalid tags or word counts are rejected.
5. Keeps completed rows in the current Streamlit session so processing can resume after a Groq rate-limit pause.
6. Displays topic/year filters, a topic trend chart and topic distribution.
7. Generates a literature-survey paragraph and rejects citations not present in the selected uploaded records.

## Technology
- Python
- Streamlit
- Pandas
- Groq API (`openai/gpt-oss-20b` by default)
- python-dotenv

## Run on Windows
1. Install Python 3.13 (64-bit).
2. Extract this ZIP and open the project folder in VS Code.
3. Open a terminal in this folder.
4. Create and activate an environment:
   ```powershell
   py -3.13 -m venv .venv
   .venv\Scripts\activate
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```
5. Copy `.env.example` to `.env` and add your own Groq key. Keep `.env` private and never upload it.
6. Start the app:
   ```powershell
   python -m streamlit run app.py
   ```

## API model and limits
The default model is `openai/gpt-oss-20b`, listed in Groq's production model documentation. Model access and rate limits depend on the Groq account. If a rate limit is reached, the app pauses and preserves completed papers in the current session; wait for the limit to reset and press **Process / resume papers** again. A valid key and available model access are required; no ZIP can guarantee a third-party API quota.

## Prompts
The prompt templates used by the application are in `prompts/`. The app sends only the fields needed for each request, not the entire CSV.

## Testing
Run local validation tests with:
```powershell
python -m unittest discover -s tests -v
```
The integration test log, 10-tag human judgement sheet and prompt-improvement comparison must be completed with actual Groq runs. They are deliberately marked pending until those runs are performed; results are not fabricated.

## Security and responsible AI
- API keys are read from `.env` or Streamlit Secrets, never hardcoded.
- Do not upload personal or confidential data.
- The sample dataset is synthetic.
- AI tags and summaries need human review.
- Literature-survey citations are checked against uploaded `paper_id` values; outside references and DOI patterns are rejected.

Deployment

Deployed on Streamlit Community Cloud.

Live Application: "Research Abstract Topic Classifier" (https://research-abstract-topic-classifier-8dugxzqlo7ujrytg2yhtpt.streamlit.app/)

The application uses "GROQ_API_KEY" and optionally "GROQ_MODEL" configured under App Settings → Secrets.

## Personal AI portfolio
The `portfolio/` folder contains the required evidence sections. Personal reflection and measured test results should be reviewed and completed by the student based on their own actual work.
