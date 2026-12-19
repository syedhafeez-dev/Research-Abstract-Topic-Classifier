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

# Testing and Validation

The application was tested using multiple inputs to verify its functionality, AI-generated outputs and error handling.

- Integration Testing: Tested the application with the Groq API to verify research abstract classification, summary generation and literature survey generation.
- Test Results: Completed 10 test cases with 10 passed and 0 failed. The test cases include normal inputs and edge cases such as very long abstracts and abstracts that do not closely match the available topic taxonomy.
- Tag Validation: Compared 10 AI-generated topic tags with personal judgement to evaluate the relevance and accuracy of the classifications.
- Prompt Improvement: Made one prompt improvement and re-tested the application to compare the outputs and evaluate whether the change improved the results.
- Evidence: Test cases, pass/fail results, tag judgement and prompt improvement comparison are documented in "test-log.md".

The application validates AI responses to ensure that topic tags follow the allowed taxonomy and generated summaries contain exactly 40 words.

## Security and responsible AI
- API keys are read from `.env` or Streamlit Secrets, never hardcoded.
- Do not upload personal or confidential data.
- The sample dataset is synthetic.
- AI tags and summaries need human review.
- Literature-survey citations are checked against uploaded `paper_id` values; outside references and DOI patterns are rejected.

## Deployment

Deployed on Streamlit Community Cloud.

Live Application: "Research Abstract Topic Classifier" (https://research-abstract-topic-classifier-8dugxzqlo7ujrytg2yhtpt.streamlit.app/)

The application uses "GROQ_API_KEY" and optionally "GROQ_MODEL" configured under App Settings → Secrets.

## Individual AI Portfolio

The "portfolio/" directory contains my individual AI portfolio, prepared as part of the Generative AI placement training programme.

It includes the following evidence:

- Prompt Templates: Five prompt examples with original prompts, improved prompts and measured results.
- AI-Assisted Coding: AI-generated coding work, a bug identification, its correction and an explanation of the fix.
- Productivity Samples: AI-assisted summary, email and slide outline, along with verification notes.
- AI Mini-Project: Research Abstract Topic Classifier documentation, prompts, implementation details, sample inputs and outputs, testing evidence and improvement results.
- Personal Reflection: A reflection on AI capabilities, limitations, learning outcomes and how I plan to use AI more effectively in future work.

The project testing evidence and personal reflection are included in the respective portfolio files.
