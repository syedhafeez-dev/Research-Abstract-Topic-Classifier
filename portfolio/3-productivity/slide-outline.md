Presentation Slide Outline

Research Abstract Topic Classifier

Slide 1: Title

- Project Title: Research Abstract Topic Classifier
- Individual AI Mini-Project
- Student Name: Syed Hafeez S.
- Department: Information Technology (IT)

Slide 2: Problem Statement

- Research papers contain lengthy abstracts.
- Manually organising abstracts by topic takes time.
- Reviewing multiple research papers can be difficult.
- A simple automated solution can make the process easier.

Slide 3: Project Objectives

- Classify research abstracts into relevant topics.
- Generate concise, plain-language summaries.
- Display research-paper information in an organised format.
- Generate a literature-survey paragraph based on selected topics.

Slide 4: Dataset

- Dataset file: "paper_abstracts.csv"
- Contains 60 sample research-paper records.
- Includes paper ID, title, year, venue, abstract and keywords.
- Supports CSV upload and data validation.
- Uses a synthetic sample dataset.

Slide 5: Technologies Used

- Python – Application development.
- Streamlit – User interface.
- Pandas – Data processing and analysis.
- Groq API – AI-powered topic classification and summarisation.
- CSV – Research-paper dataset storage.

Slide 6: Application Workflow

1. Upload the research-paper CSV file.
2. Validate the uploaded dataset.
3. Preview the research-paper records.
4. Calculate year-wise and venue-wise paper counts using Pandas.
5. Use the Groq API for topic classification and summaries.
6. Display, filter and analyse the results.

Slide 7: AI Safeguards and Validation

- Uses a predefined topic taxonomy.
- Assigns 1–3 topic tags to each paper.
- Validates the 40-word summary requirement.
- Checks literature-survey citations against uploaded paper IDs.
- Prevents unsupported external references.
- Handles invalid AI responses and API errors.

Slide 8: Application Demonstration

- CSV upload and dataset preview.
- Research-paper classification results.
- Generated plain-language summaries.
- Topic filters and trend chart.
- Literature-survey paragraph with paper ID citations.

Slide 9: Testing and Improvement

- Tested the application with at least 10 test inputs.
- Recorded test outcomes in "test-log.md".
- Checked edge cases, including abstracts outside the predefined taxonomy and long abstracts.
- Compared AI-generated topic tags with manual judgement.
- Made one prompt improvement and evaluated the results.

Slide 10: Conclusion and Future Scope

- Developed an AI-powered research abstract classification application.
- Combined Streamlit, Pandas and the Groq API.
- Improved the organisation and review of research abstracts.
- Learned about prompt engineering, API integration and AI output validation.
- Future scope includes supporting larger datasets and improving classification accuracy.