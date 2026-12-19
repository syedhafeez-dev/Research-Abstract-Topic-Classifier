Project Summary

Research Abstract Topic Classifier

The Research Abstract Topic Classifier is an AI-powered web application developed using Python, Streamlit, Pandas and the Groq API. It helps organise and analyse research-paper abstracts by automatically assigning topic tags and generating concise, plain-language summaries.

Users can upload a CSV dataset containing research-paper details such as paper ID, title, publication year, venue, abstract and keywords. The application validates the uploaded dataset, checks the required columns and displays a preview of the records.

Pandas is used to process the dataset and calculate year-wise and venue-wise paper counts. The Groq API is used to classify research abstracts into predefined topics and generate 40-word summaries for individual papers.

The application also provides filtering options, a topic trend chart and a literature-survey paragraph for a selected topic. The literature survey uses paper IDs from the uploaded dataset and validates the citations to avoid unsupported references.

The project combines data processing and AI-powered text analysis to make research-paper organisation and review easier and more efficient.