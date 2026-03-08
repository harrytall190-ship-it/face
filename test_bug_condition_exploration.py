"""
Bug Condition Exploration Test for Results Display Formatting

**Validates: Requirements 2.1, 2.2, 2.3, 2.4**

This test is designed to FAIL on unfixed code to confirm the bug exists.
The bug: Groq API responses are accessed using dictionary syntax instead of
attribute syntax, causing exceptions that trigger fallback logic which returns
the entire ChatCompletion object as a string.

EXPECTED OUTCOME ON UNFIXED CODE: Test FAILS
- visual_analysis contains "ChatCompletion(id=" substring
- glowup_plan contains "ChatCompletion(id=" substring

This confirms the bug exists and surfaces counterexamples.

After the fix is implemented, this same test will PASS, confirming the fix works.
"""

import numpy as np
import cv2
import requests
import pytest
from hypothesis import given, strategies as st, settings, HealthCheck


def create_synthetic_face_image() -> bytes:
    """Create a simple synthetic grayscale image for testing."""
    img = np.full((256, 256, 3), 128, dtype=np.uint8)
    success, buffer = cv2.imencode(".png", img)
    if not success:
        raise RuntimeError("Failed to encode synthetic image")
    return buffer.tobytes()


def upload_three_images_to_analyze() -> dict:
    """
    Upload 3 synthetic images to the /analyze endpoint.
    Returns the JSON response.
    """
    img_bytes = create_synthetic_face_image()
    
    # Create 3 files (front, left profile, right profile)
    files = [
        ("files", (f"test_{i}.png", img_bytes, "image/png"))
        for i in range(3)
    ]
    
    resp = requests.post("http://127.0.0.1:8000/analyze", files=files)
    
    # Return response regardless of status code
    # We'll handle different status codes in the test
    return {"status_code": resp.status_code, "body": resp.json()}


@pytest.mark.skip(reason="Server must be running at http://127.0.0.1:8000")
def test_bug_condition_visual_analysis_returns_raw_chatcompletion():
    """
    Property 1: Bug Condition - Groq Response Returns Raw ChatCompletion String
    
    Test that visual_analysis field contains raw ChatCompletion object string
    instead of clean text content.
    
    EXPECTED ON UNFIXED CODE: FAILS (visual_analysis contains "ChatCompletion(")
    EXPECTED AFTER FIX: PASSES (visual_analysis contains clean text)
    
    **Validates: Requirements 2.1, 2.3**
    """
    response = upload_three_images_to_analyze()
    
    # Check that response has the expected structure
    assert "visual_analysis" in response, "Response missing visual_analysis field"
    
    visual_analysis = response["visual_analysis"]
    
    # On UNFIXED code, this assertion will FAIL because visual_analysis
    # contains the raw ChatCompletion object string like:
    # "ChatCompletion(id='chatcmpl-...', choices=[...])"
    #
    # After the fix, this assertion will PASS because visual_analysis
    # will contain clean text extracted from the response.
    assert "ChatCompletion(" not in visual_analysis, (
        f"Bug detected: visual_analysis contains raw ChatCompletion object. "
        f"First 200 chars: {visual_analysis[:200]}"
    )
    
    # Additional check: clean text should not contain internal object representations
    assert "choices=[" not in visual_analysis, (
        f"Bug detected: visual_analysis contains object internals. "
        f"First 200 chars: {visual_analysis[:200]}"
    )
    
    # Clean text should be reasonable length (not a massive object dump)
    assert len(visual_analysis) < 3000, (
        f"Bug detected: visual_analysis is too long ({len(visual_analysis)} chars), "
        f"likely a full object dump instead of extracted content"
    )


@pytest.mark.skip(reason="Server must be running at http://127.0.0.1:8000")
def test_bug_condition_glowup_plan_returns_raw_chatcompletion():
    """
    Property 1: Bug Condition - Groq Response Returns Raw ChatCompletion String
    
    Test that glowup_plan field contains raw ChatCompletion object string
    instead of clean markdown-formatted text.
    
    EXPECTED ON UNFIXED CODE: FAILS (glowup_plan contains "ChatCompletion(")
    EXPECTED AFTER FIX: PASSES (glowup_plan contains clean markdown text)
    
    **Validates: Requirements 2.2, 2.4**
    """
    response = upload_three_images_to_analyze()
    
    # Check that response has the expected structure
    assert "glowup_plan" in response, "Response missing glowup_plan field"
    
    glowup_plan = response["glowup_plan"]
    
    # On UNFIXED code, this assertion will FAIL because glowup_plan
    # contains the raw ChatCompletion object string
    #
    # After the fix, this assertion will PASS because glowup_plan
    # will contain clean markdown-formatted text
    assert "ChatCompletion(" not in glowup_plan, (
        f"Bug detected: glowup_plan contains raw ChatCompletion object. "
        f"First 200 chars: {glowup_plan[:200]}"
    )
    
    # Additional check: clean text should not contain internal object representations
    assert "choices=[" not in glowup_plan, (
        f"Bug detected: glowup_plan contains object internals. "
        f"First 200 chars: {glowup_plan[:200]}"
    )
    
    # Clean text should be reasonable length (not a massive object dump)
    assert len(glowup_plan) < 3000, (
        f"Bug detected: glowup_plan is too long ({len(glowup_plan)} chars), "
        f"likely a full object dump instead of extracted content"
    )


@pytest.mark.skip(reason="Server must be running at http://127.0.0.1:8000")
def test_bug_condition_combined_check():
    """
    Combined test checking both visual_analysis and glowup_plan in a single request.
    
    This test demonstrates the full bug: both Groq API calls return raw object strings.
    
    EXPECTED ON UNFIXED CODE: FAILS (both fields contain "ChatCompletion(")
    EXPECTED AFTER FIX: PASSES (both fields contain clean text)
    
    **Validates: Requirements 2.1, 2.2, 2.3, 2.4**
    """
    response = upload_three_images_to_analyze()
    
    # Verify response structure
    assert "visual_analysis" in response
    assert "glowup_plan" in response
    
    visual_analysis = response["visual_analysis"]
    glowup_plan = response["glowup_plan"]
    
    # Document the counterexamples found
    counterexamples = []
    
    if "ChatCompletion(" in visual_analysis:
        counterexamples.append(
            f"visual_analysis contains raw ChatCompletion: {visual_analysis[:300]}"
        )
    
    if "ChatCompletion(" in glowup_plan:
        counterexamples.append(
            f"glowup_plan contains raw ChatCompletion: {glowup_plan[:300]}"
        )
    
    # On unfixed code, this will fail and print the counterexamples
    assert len(counterexamples) == 0, (
        f"Bug detected in {len(counterexamples)} field(s):\n" +
        "\n\n".join(counterexamples)
    )


if __name__ == "__main__":
    """
    Manual test runner for exploration.
    
    To run this test manually:
    1. Start the FastAPI server: uvicorn app.main:app --reload
    2. Run: python test_bug_condition_exploration.py
    """
    print("=" * 80)
    print("Bug Condition Exploration Test")
    print("=" * 80)
    print()
    print("This test is designed to FAIL on unfixed code.")
    print("Failure confirms the bug exists and surfaces counterexamples.")
    print()
    print("Starting test...")
    print()
    
    try:
        result = upload_three_images_to_analyze()
        status_code = result["status_code"]
        response = result["body"]
        
        print("Response received:")
        print(f"  Status Code: {status_code}")
        print(f"  Fields: {list(response.keys())}")
        print()
        
        # If we got an error, print it and explain
        if status_code != 200:
            print(f"ERROR: Server returned status {status_code}")
            print(f"Response: {response}")
            print()
            print("Note: This test requires images with detectable faces.")
            print("The synthetic images may not contain faces MediaPipe can detect.")
            print("To properly test the bug, we need real face images or to mock the Groq API.")
            exit(1)
        
        # Check visual_analysis
        visual_analysis = response.get("visual_analysis", "")
        print("visual_analysis field:")
        print(f"  Length: {len(visual_analysis)} characters")
        print(f"  First 300 chars: {visual_analysis[:300]}")
        print(f"  Contains 'ChatCompletion(': {('ChatCompletion(' in visual_analysis)}")
        print()
        
        # Check glowup_plan
        glowup_plan = response.get("glowup_plan", "")
        print("glowup_plan field:")
        print(f"  Length: {len(glowup_plan)} characters")
        print(f"  First 300 chars: {glowup_plan[:300]}")
        print(f"  Contains 'ChatCompletion(': {('ChatCompletion(' in glowup_plan)}")
        print()
        
        # Summary
        print("=" * 80)
        print("COUNTEREXAMPLES FOUND:")
        print("=" * 80)
        
        if "ChatCompletion(" in visual_analysis:
            print("✗ visual_analysis contains raw ChatCompletion object")
            print(f"  Evidence: {visual_analysis[:200]}")
            print()
        else:
            print("✓ visual_analysis contains clean text (bug may be fixed)")
            print()
        
        if "ChatCompletion(" in glowup_plan:
            print("✗ glowup_plan contains raw ChatCompletion object")
            print(f"  Evidence: {glowup_plan[:200]}")
            print()
        else:
            print("✓ glowup_plan contains clean text (bug may be fixed)")
            print()
        
        print("=" * 80)
        
    except Exception as e:
        print(f"Error during test: {e}")
        import traceback
        traceback.print_exc()
