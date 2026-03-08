# Bugfix Requirements Document

## Introduction

The GlowUp AI frontend displays raw API response objects (ChatCompletion object representations) instead of formatted, user-friendly text. This occurs because the backend helper functions incorrectly attempt dictionary-style access on Groq API response objects, causing exceptions that trigger fallback logic which converts the entire response object to a string. Users see confusing Python object representations like `ChatCompletion(id='...', choices=[...])` instead of clean, readable content.

## Bug Analysis

### Current Behavior (Defect)

1.1 WHEN `analyze_images_with_groq()` receives a Groq API response THEN the system attempts dictionary access `resp.choices[0].message["content"]` which raises an exception, causing the function to return `str(resp)` (the entire ChatCompletion object as a string)

1.2 WHEN `synthesize_glowup_plan()` receives a Groq API response THEN the system attempts dictionary access `resp.choices[0].message["content"]` which raises an exception, causing the function to return `str(resp)` (the entire ChatCompletion object as a string)

1.3 WHEN the frontend displays `visual_analysis` field THEN the system shows the raw ChatCompletion string representation instead of the extracted message content

1.4 WHEN the frontend displays `glowup_plan` field THEN the system shows the raw ChatCompletion string representation instead of the extracted message content

1.5 WHEN the frontend displays `geometric_scores` with missing or empty metric values THEN the system shows "N/A" for all metrics even when valid data exists in nested structures

### Expected Behavior (Correct)

2.1 WHEN `analyze_images_with_groq()` receives a Groq API response THEN the system SHALL use attribute access `resp.choices[0].message.content` to extract the text content and return only the message string

2.2 WHEN `synthesize_glowup_plan()` receives a Groq API response THEN the system SHALL use attribute access `resp.choices[0].message.content` to extract the text content and return only the message string

2.3 WHEN the frontend displays `visual_analysis` field THEN the system SHALL show clean, formatted text extracted from the API response

2.4 WHEN the frontend displays `glowup_plan` field THEN the system SHALL render the markdown-formatted plan text using Streamlit's markdown renderer

2.5 WHEN the frontend displays `geometric_scores` with valid metric data THEN the system SHALL show the actual numeric values or properly formatted metric information

### Unchanged Behavior (Regression Prevention)

3.1 WHEN MediaPipe successfully detects landmarks in an image THEN the system SHALL CONTINUE TO compute geometric metrics correctly

3.2 WHEN the Ragie retrieval returns advice chunks THEN the system SHALL CONTINUE TO join them with newlines and return the concatenated text

3.3 WHEN the annotated image is generated successfully THEN the system SHALL CONTINUE TO encode it as base64 and include it in the response

3.4 WHEN any API call fails with an exception THEN the system SHALL CONTINUE TO return appropriate error responses with stage information

3.5 WHEN the frontend receives a valid API response THEN the system SHALL CONTINUE TO display results in the Results tab and annotated image in the Annotated Image tab

3.6 WHEN users upload fewer than 3 images THEN the system SHALL CONTINUE TO show a validation error requiring at least 3 images
