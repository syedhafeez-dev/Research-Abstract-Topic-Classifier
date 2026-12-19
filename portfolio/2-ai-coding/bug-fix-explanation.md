AI Coding Evidence: Model ID Configuration Bug

1. Bug Observed

During application testing, the Research Abstract Topic Classifier returned a Groq API HTTP 404 error. The error indicated that the configured model, "llama-3.3-70b-versatile", did not exist or was not accessible to the account.

As a result, the application could not process research-paper abstracts using the configured model.

2. How the Bug Was Identified

The error occurred while processing an uploaded research-paper CSV file.

To identify the cause, the model ID specified in the application's configuration was checked against Groq's supported production model catalogue. This helped identify that the previously configured model was no longer suitable for the application's API requests.

3. Fix Implemented

The default model ID was updated from:

"llama-3.3-70b-versatile"

to:

"openai/gpt-oss-20b"

The application was also updated to support model configuration through the "GROQ_MODEL" environment variable. This allows the model to be changed without modifying the application source code.

Additionally, two improvements were included:

- Rate-limit handling: When Groq returns an HTTP 429 response, the application pauses processing instead of immediately continuing to send requests.
- Resumable processing: Completed paper results are retained in Streamlit session state, allowing processing to continue without unnecessarily repeating already completed work after a rate-limit interruption.

4. Why the Fix Helps

The updated default model is listed in Groq's production model catalogue, making it a more appropriate configuration for the application.

Environment-based configuration makes model changes easier to manage. Rate-limit handling reduces repeated unsuccessful requests, while session-state storage helps preserve completed results during temporary interruptions.

However, successful API access and request limits still depend on the availability of the selected model and the user's Groq account permissions and quota.

5. Verification

The updated configuration and processing behaviour were checked during application testing.

The application uses the new model ID by default and supports overriding it through the "GROQ_MODEL" environment variable. Completed results are retained in session state during processing interruptions.

6. Student Explanation

The bug occurred because the application was using an outdated or inaccessible Groq model ID. This caused an HTTP 404 error when the application tried to process research abstracts.

I fixed the issue by changing the default model to "openai/gpt-oss-20b" and making the model configurable through an environment variable.

I also improved the application to handle HTTP 429 rate-limit errors and retain completed results using Streamlit session state. These changes make the application more reliable and help avoid repeating completed work.