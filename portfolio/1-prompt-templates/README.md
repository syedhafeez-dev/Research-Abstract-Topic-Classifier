Five Prompt Templates

The application uses five prompt templates stored in the top-level "prompts/" directory. Each template is designed to support a specific task in the Research Abstract Topic Classifier.

Each prompt includes a weak version, an improved version, and a representative input/output example. Measured results and comparisons are recorded only after the corresponding prompts have been executed and tested.

1. Topic Tagging and 40-Word Summary — "prompts/01_topic_tagging_and_summary.txt"
   Assigns relevant topics from the predefined taxonomy and generates an exactly 40-word summary based on the research abstract.

2. Literature Survey — "prompts/02_literature_survey.txt"
   Generates a concise literature-survey paragraph using only the research-paper records provided in the uploaded CSV file.

3. Prompt Improvement — "prompts/03_prompt_improvement.txt"
   Defines the baseline and improved prompts for comparison and evaluates whether the changes improve the generated results.

4. Test-Case Checking — "prompts/04_test_case_prompt.txt"
   Specifies validation checks for topic labels, summary word count, source-grounded citations, and unsupported information.

5. Privacy and Grounding — "prompts/05_privacy_and_grounding.txt"
   Establishes guidelines for using only supplied CSV records, protecting confidential information, and avoiding fabricated research details.

Evaluation note: Actual model outputs and measured comparison results must be recorded after running the prompts. No performance improvements or test results are claimed without execution evidence.