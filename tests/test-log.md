# Testing and Improvement Log

Testing and Improvement Log

Test 1 – Initial Processing

- Expected: Application should process the input successfully.
- Actual: Initial processing completed successfully.
- Status: PASS

Test 2 – Topic Tags and Summary

- Expected: Generate 1–3 topic tags and an exactly 40-word summary.
- Actual: Topic tag generated: Machine Learning Model.
- Status: PASS

Test 3 – Error Check

- Expected: Application should detect and display an error for invalid input.
- Actual: Error message was correctly displayed.
- Status: PASS

Test 4 – Normal Research Abstract

- Expected: A normal research abstract should be processed successfully.
- Actual: Abstract was successfully processed.
- Status: PASS

Test 5 – Abstract Outside Topic Taxonomy

- Expected: The application should classify an abstract outside the defined taxonomy as Other.
- Actual: The abstract was classified as Other.
- Status: PASS

Test 6 – Very Long Abstract

- Expected: A very long abstract should be processed successfully.
- Actual: Very long abstract was successfully processed.
- Status: PASS

Test 7 – Keywords and Topic Tag Matching

- Expected: Relevant topic tags should be generated based on the research abstract and keywords.
- Actual: Relevant topic tags were generated.
- Status: PASS

Test 8 – Duplicate Paper ID

- Expected: The application should detect duplicate paper IDs and display an appropriate error message.
- Actual: Duplicate ID error message was displayed.
- Status: PASS

Test 9 – Missing Abstract

- Expected: The application should detect an empty abstract and display an appropriate error message.
- Actual: Empty abstract message was displayed.
- Status: PASS

Test 10 – Valid Abstract with Missing Keywords

- Expected: A valid abstract should be processed successfully even when keywords are missing.
- Actual: Abstract was successfully processed.
- Status: PASS

---

Overall Test Results

- Total Tests: 10
- Passed: 10
- Failed: 0
- Overall Status: PASS

## Topic Tag Comparison with Manual Judgement

The AI-generated topic tags were compared with manual judgement for the test inputs.

| Test | AI Generated Result | My Manual Judgement | Status |
|---|---|---|---|
| Test 1 | Other | Outside the defined taxonomy | Match |
| Test 2 | Machine Learning Model | Machine Learning | Match |
| Test 3 | Paper ID error | Correct validation error expected | PASS |
| Test 4 | AI Ethics | AI Ethics | Match |
| Test 5 | Other | Outside the defined taxonomy | Match |
| Test 6 | Machine Learning | Machine Learning | Match |
| Test 7 | Relevant topic tags | Relevant topic tags | Match |
| Test 8 | Duplicate ID error | Duplicate ID validation expected | PASS |
| Test 9 | Empty abstract error | Empty abstract validation expected | PASS |
| Test 10 | Other | Outside the defined taxonomy | Match |

### Comparison Summary

- AI-generated topic tags were checked against manual judgement.
- Relevant topic tags were generated for supported abstracts.
- Abstracts outside the defined taxonomy were classified as Other.
- Duplicate paper IDs and empty abstracts were handled with appropriate validation messages.
- A long abstract was successfully processed.
- No fabricated references or DOIs were introduced.