# Problem statement and workflow

## Problem
Students and researchers need a faster way to organise research abstracts by topic and prepare an initial literature-survey paragraph.

## Workflow
1. Upload a CSV with `paper_id`, `title`, `year`, `venue`, `abstract` and `keywords`.
2. Validate required columns, unique paper IDs, non-empty abstracts and numeric years.
3. Calculate year and venue counts using pandas.
4. Send one paper record at a time to Groq.
5. Validate that 1–3 returned tags belong to the allowed taxonomy and the summary has exactly 40 words.
6. Retain completed records and resume after a rate-limit pause.
7. Display filtered tagged papers and topic trends.
8. Generate a survey paragraph for one selected topic and validate every citation against uploaded paper IDs.

## Limitations
The included 60-row dataset is synthetic. Groq access, model availability and rate limits depend on the API account. AI outputs require human review.
