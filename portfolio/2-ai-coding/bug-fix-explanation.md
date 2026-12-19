# AI coding evidence: model ID configuration bug

## Bug observed
The earlier application defaulted to `llama-3.3-70b-versatile`. The user received a Groq 404 response saying that the model did not exist or was not accessible for the account.

## How it was found
The error appeared in the app while processing the uploaded research-paper CSV. The model ID in the application configuration was compared with Groq's current supported-model documentation.

## Fix
The default was changed to `openai/gpt-oss-20b`, and it can be overridden with the `GROQ_MODEL` environment variable. The app also pauses on HTTP 429 and retains completed papers in Streamlit session state, so a rate-limit pause does not restart already completed work.

## Why the fix helps
The default now points to a model listed in Groq's production model catalogue. Resumable processing avoids losing completed results when the account temporarily reaches its request limit. Model access and quota still depend on the user's Groq account.

## Student explanation
Read this file, run the app, and explain the error and fix in your own words before submitting.
