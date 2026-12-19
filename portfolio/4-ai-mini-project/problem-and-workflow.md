Problem Statement and Workflow

Research Abstract Topic Classifier

1. Problem Statement

Research students and researchers often need to review and organise large numbers of research-paper abstracts. Manually classifying abstracts by topic and preparing an initial literature-survey paragraph can be time-consuming.

The Research Abstract Topic Classifier provides an AI-powered solution to simplify this process. It classifies research abstracts using predefined topic categories, generates concise plain-language summaries and prepares a literature-survey paragraph based on the uploaded research-paper dataset.

2. Application Workflow

1. CSV Upload: Upload a CSV file containing the columns "paper_id", "title", "year", "venue", "abstract" and "keywords".

2. Dataset Validation: Validate the required columns, unique paper IDs, non-empty abstracts and numeric publication years.

3. Data Analysis: Use Pandas to calculate year-wise and venue-wise research-paper counts.

4. AI Processing: Send individual research-paper records to the Groq API for topic classification and summary generation.

5. Output Validation: Check that each paper receives 1–3 topic tags from the predefined taxonomy and that its generated summary contains exactly 40 words.

6. Rate-Limit Handling: Retain completed records and support continuation after API rate-limit pauses.

7. Results Display: Display classified research papers with filtering options and a topic trend chart.

8. Literature Survey Generation: Generate a literature-survey paragraph for a selected topic and validate every cited paper ID against the uploaded dataset.

3. Project Limitations

- The included 60-row sample dataset contains synthetic research-paper records.
- Groq API access and model availability depend on the API account and selected model.
- API rate limits may affect processing time.
- AI-generated topic tags, summaries and literature-survey content require human review to ensure accuracy and relevance.