# Implementation Plan

- [x] 1. Write bug condition exploration test
  - **Property 1: Bug Condition** - Groq Response Returns Raw ChatCompletion String
  - **CRITICAL**: This test MUST FAIL on unfixed code - failure confirms the bug exists
  - **DO NOT attempt to fix the test or the code when it fails**
  - **NOTE**: This test encodes the expected behavior - it will validate the fix when it passes after implementation
  - **GOAL**: Surface counterexamples that demonstrate the bug exists
  - **Scoped PBT Approach**: Scope the property to concrete failing cases - API calls to `/analyze` with 3 valid face images
  - Test that `visual_analysis` and `glowup_plan` fields contain raw ChatCompletion object strings (e.g., starting with "ChatCompletion(id=")
  - Upload 3 test images (front, left profile, right profile) to `/analyze` endpoint
  - Assert that response contains `ChatCompletion(` substring in `visual_analysis` field
  - Assert that response contains `ChatCompletion(` substring in `glowup_plan` field
  - Run test on UNFIXED code
  - **EXPECTED OUTCOME**: Test FAILS (this is correct - it proves the bug exists)
  - Document counterexamples found: exact strings returned showing raw object dumps
  - Mark task complete when test is written, run, and failure is documented
  - _Requirements: 2.1, 2.2, 2.3, 2.4_

- [x] 2. Write preservation property tests (BEFORE implementing fix)
  - **Property 2: Preservation** - Non-Groq Functionality Unchanged
  - **IMPORTANT**: Follow observation-first methodology
  - Observe behavior on UNFIXED code for non-Groq code paths
  - Write property-based tests capturing observed behavior patterns from Preservation Requirements
  - Property-based testing generates many test cases for stronger guarantees
  - Test MediaPipe analysis: Upload 3 images and record `geometric_scores` values
  - Test Ragie retrieval: Record `retrieved_advice` content structure
  - Test error handling: Upload invalid inputs (non-images, <3 images) and record error responses
  - Test annotated image: Record `annotated_image_base64` output
  - Test global metric map: Record structure with frontal_symmetry, left_profile, right_profile fields
  - Write property-based tests asserting these behaviors remain unchanged
  - Run tests on UNFIXED code
  - **EXPECTED OUTCOME**: Tests PASS (this confirms baseline behavior to preserve)
  - Mark task complete when tests are written, run, and passing on unfixed code
  - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 3.6_

- [-] 3. Fix Groq API response content extraction

  - [ ] 3.1 Change dictionary access to attribute access in analyze_images_with_groq()
    - Open `app/main.py` and locate `analyze_images_with_groq()` function (line ~28)
    - Find line ~53 containing `return resp.choices[0].message["content"]`
    - Replace with `return resp.choices[0].message.content`
    - Verify syntax is correct (attribute access using dot notation)
    - _Bug_Condition: isBugCondition(code_line) where code_line contains 'resp.choices[0].message["content"]' and resp is ChatCompletion_
    - _Expected_Behavior: Extract clean text content string using attribute access, not entire object representation_
    - _Preservation: MediaPipe analysis, Ragie retrieval, error handling, multi-image validation, frontend rendering remain unchanged_
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 3.1, 3.2, 3.3, 3.4, 3.5, 3.6_

  - [ ] 3.2 Change dictionary access to attribute access in synthesize_glowup_plan()
    - Locate `synthesize_glowup_plan()` function in `app/main.py` (line ~72)
    - Find line ~90 containing `return resp.choices[0].message["content"]`
    - Replace with `return resp.choices[0].message.content`
    - Verify syntax is correct (attribute access using dot notation)
    - _Bug_Condition: isBugCondition(code_line) where code_line contains 'resp.choices[0].message["content"]' and resp is ChatCompletion_
    - _Expected_Behavior: Extract clean text content string using attribute access, not entire object representation_
    - _Preservation: MediaPipe analysis, Ragie retrieval, error handling, multi-image validation, frontend rendering remain unchanged_
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 3.1, 3.2, 3.3, 3.4, 3.5, 3.6_

  - [ ] 3.3 Verify bug condition exploration test now passes
    - **Property 1: Expected Behavior** - Clean Text Content Extraction
    - **IMPORTANT**: Re-run the SAME test from task 1 - do NOT write a new test
    - The test from task 1 encodes the expected behavior
    - When this test passes, it confirms the expected behavior is satisfied
    - Run bug condition exploration test from step 1
    - Upload 3 test images to `/analyze` endpoint
    - Assert that `visual_analysis` contains clean readable text (NOT starting with "ChatCompletion(")
    - Assert that `glowup_plan` contains markdown-formatted text (NOT starting with "ChatCompletion(")
    - Assert that content length is reasonable (50-2000 characters, not 5000+ character object dumps)
    - **EXPECTED OUTCOME**: Test PASSES (confirms bug is fixed)
    - _Requirements: 2.1, 2.2, 2.3, 2.4_

  - [ ] 3.4 Verify preservation tests still pass
    - **Property 2: Preservation** - Non-Groq Functionality Unchanged
    - **IMPORTANT**: Re-run the SAME tests from task 2 - do NOT write new tests
    - Run preservation property tests from step 2
    - Verify MediaPipe `geometric_scores` are identical to baseline
    - Verify Ragie `retrieved_advice` structure is identical to baseline
    - Verify error handling responses are identical to baseline
    - Verify `annotated_image_base64` output is identical to baseline
    - Verify global metric map structure is identical to baseline
    - **EXPECTED OUTCOME**: Tests PASS (confirms no regressions)
    - Confirm all tests still pass after fix (no regressions)

- [ ] 4. Checkpoint - Ensure all tests pass
  - Run all property-based tests (bug condition + preservation)
  - Verify frontend displays clean text in Results tab
  - Verify no regressions in MediaPipe, Ragie, or error handling
  - Ask the user if questions arise
