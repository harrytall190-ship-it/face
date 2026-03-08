"""
Preservation Property Tests - Baseline Behavior Capture

**Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.5, 3.6**

These tests capture the baseline behavior that MUST remain unchanged after the fix.
They focus on error handling and validation paths that don't require real face images.

EXPECTED OUTCOME ON UNFIXED CODE: All tests PASS (establishes baseline)
EXPECTED OUTCOME AFTER FIX: All tests PASS (confirms no regressions)
"""

import numpy as np
import cv2
import requests
import pytest
from typing import Dict, Any


def create_synthetic_image(seed: int = 42) -> bytes:
    """Create a simple synthetic image for testing."""
    np.random.seed(seed)
    img = np.full((256, 256, 3), 128, dtype=np.uint8)
    noise = np.random.randint(-20, 20, (256, 256, 3), dtype=np.int16)
    img = np.clip(img.astype(np.int16) + noise, 0, 255).astype(np.uint8)
    
    success, buffer = cv2.imencode(".png", img)
    if not success:
        raise RuntimeError("Failed to encode synthetic image")
    return buffer.tobytes()


def upload_images(num_images: int = 3) -> Dict[str, Any]:
    """Upload synthetic images to the /analyze endpoint."""
    files = [
        ("files", (f"test_{i}.png", create_synthetic_image(seed=i), "image/png"))
        for i in range(num_images)
    ]
    
    try:
        resp = requests.post("http://127.0.0.1:8000/analyze", files=files, timeout=30)
        return {"status_code": resp.status_code, "body": resp.json()}
    except requests.exceptions.RequestException as e:
        return {"status_code": 0, "body": {"error": str(e)}}


def upload_invalid_files(content: bytes, content_type: str, num_files: int = 3) -> Dict[str, Any]:
    """Upload invalid files to test error handling."""
    files = [
        ("files", (f"test{i}.txt", content, content_type))
        for i in range(num_files)
    ]
    
    try:
        resp = requests.post("http://127.0.0.1:8000/analyze", files=files, timeout=10)
        return {"status_code": resp.status_code, "body": resp.json()}
    except requests.exceptions.RequestException as e:
        return {"status_code": 0, "body": {"error": str(e)}}


# ============================================================================
# Property 2: Preservation - Error Handling (Requirement 3.6)
# ============================================================================

def test_preservation_error_too_few_images():
    """
    Property 2: Preservation - Error Handling for Too Few Images
    
    Test that uploading fewer than 3 images returns a 400 error.
    This behavior must remain unchanged after the fix.
    
    EXPECTED: PASSES on unfixed code (establishes baseline)
    EXPECTED: PASSES after fix (confirms no regression)
    
    **Validates: Requirement 3.6**
    """
    # Upload only 1 image (should fail validation)
    response = upload_images(num_images=1)
    
    # Should return 400 error
    assert response["status_code"] == 400, (
        f"Expected 400 error for <3 images, got {response['status_code']}"
    )
    
    body = response["body"]
    
    # Verify error message mentions the requirement
    assert "detail" in body, "Error response should have 'detail' field"
    detail = body["detail"]
    assert "3" in detail or "three" in detail.lower(), (
        f"Error message should mention 3 images requirement: {detail}"
    )
    
    print(f"✓ Preservation confirmed: <3 images returns 400 error")
    print(f"  Error detail: {detail}")


def test_preservation_error_two_images():
    """
    Property 2: Preservation - Error Handling for Two Images
    
    Test that uploading exactly 2 images returns a 400 error.
    
    **Validates: Requirement 3.6**
    """
    response = upload_images(num_images=2)
    
    assert response["status_code"] == 400, (
        f"Expected 400 error for 2 images, got {response['status_code']}"
    )
    
    body = response["body"]
    assert "detail" in body
    detail = body["detail"]
    assert "3" in detail or "three" in detail.lower()
    
    print(f"✓ Preservation confirmed: 2 images returns 400 error")


def test_preservation_error_non_image_files():
    """
    Property 2: Preservation - Error Handling for Non-Image Files
    
    Test that uploading non-image files returns a 400 error.
    
    **Validates: Requirement 3.4**
    """
    # Upload text files instead of images
    response = upload_invalid_files(b"not an image", "text/plain", num_files=3)
    
    # Should return 400 error
    assert response["status_code"] == 400, (
        f"Expected 400 error for non-image files, got {response['status_code']}"
    )
    
    body = response["body"]
    
    # Verify error message mentions images
    assert "detail" in body, "Error response should have 'detail' field"
    detail = body["detail"]
    assert "image" in detail.lower(), (
        f"Error message should mention images: {detail}"
    )
    
    print(f"✓ Preservation confirmed: non-image files return 400 error")
    print(f"  Error detail: {detail}")


def test_preservation_error_corrupted_image():
    """
    Property 2: Preservation - Error Handling for Corrupted Images
    
    Test that uploading corrupted image data returns an error.
    
    **Validates: Requirement 3.4**
    """
    # Upload corrupted image data (PNG header but invalid content)
    corrupted_data = b"\x89PNG\r\n\x1a\n" + b"corrupted_data_here"
    response = upload_invalid_files(corrupted_data, "image/png", num_files=3)
    
    # Should return an error (400 or 500)
    assert response["status_code"] >= 400, (
        f"Expected error status code, got {response['status_code']}"
    )
    
    body = response["body"]
    
    # Error response should have either 'detail' (HTTPException) or 'error' (stage-aware)
    assert "detail" in body or "error" in body, (
        "Error response should have 'detail' or 'error' field"
    )
    
    if "error" in body:
        error = body["error"]
        assert isinstance(error, dict), "error field should be a dictionary"
        assert "stage" in error, "Stage-aware error should have 'stage' field"
        assert "detail" in error, "Stage-aware error should have 'detail' field"
        print(f"✓ Preservation confirmed: corrupted image returns stage-aware error")
        print(f"  Stage: {error['stage']}, Detail: {error['detail'][:100]}")
    else:
        print(f"✓ Preservation confirmed: corrupted image returns HTTPException")
        print(f"  Detail: {body['detail'][:100]}")


# ============================================================================
# Property 2: Preservation - Response Structure (Requirements 3.1-3.5)
# ============================================================================

def test_preservation_response_structure_with_no_face():
    """
    Property 2: Preservation - Response Structure When No Face Detected
    
    Test that when MediaPipe cannot detect a face, the error response
    has the expected structure and mentions MediaPipe.
    
    **Validates: Requirements 3.1, 3.4**
    """
    # Upload 3 synthetic images (no detectable faces)
    response = upload_images(num_images=3)
    
    # Should return 400 error (no face detected)
    assert response["status_code"] == 400, (
        f"Expected 400 error for no face detected, got {response['status_code']}"
    )
    
    body = response["body"]
    
    # Verify error message mentions MediaPipe or face detection
    assert "detail" in body, "Error response should have 'detail' field"
    detail = body["detail"]
    assert "mediapipe" in detail.lower() or "face" in detail.lower(), (
        f"Error message should mention MediaPipe or face detection: {detail}"
    )
    
    print(f"✓ Preservation confirmed: no face detected returns appropriate error")
    print(f"  Error detail: {detail}")


def test_preservation_validation_order():
    """
    Property 2: Preservation - Validation Order
    
    Test that validation happens in the correct order:
    1. Number of images check (before face detection)
    2. Image type check (before face detection)
    3. Face detection check (after image validation)
    
    **Validates: Requirements 3.4, 3.6**
    """
    # Test 1: Too few images should fail before face detection
    response1 = upload_images(num_images=1)
    assert response1["status_code"] == 400
    assert "3" in response1["body"]["detail"] or "three" in response1["body"]["detail"].lower()
    
    # Test 2: Non-image files should fail before face detection
    response2 = upload_invalid_files(b"text", "text/plain", num_files=3)
    assert response2["status_code"] == 400
    assert "image" in response2["body"]["detail"].lower()
    
    # Test 3: Valid images but no face should fail at face detection
    response3 = upload_images(num_images=3)
    assert response3["status_code"] == 400
    assert "face" in response3["body"]["detail"].lower() or "mediapipe" in response3["body"]["detail"].lower()
    
    print(f"✓ Preservation confirmed: validation order is correct")
    print(f"  1. Number of images check")
    print(f"  2. Image type check")
    print(f"  3. Face detection check")


# ============================================================================
# Property 2: Preservation - Endpoint Behavior
# ============================================================================

def test_preservation_endpoint_accepts_post():
    """
    Property 2: Preservation - Endpoint Accepts POST Requests
    
    Test that the /analyze endpoint accepts POST requests.
    
    **Validates: Requirement 3.5**
    """
    response = upload_images(num_images=3)
    
    # Should not return 405 Method Not Allowed
    assert response["status_code"] != 405, (
        "Endpoint should accept POST requests"
    )
    
    # Should return 400 (validation error) or 200 (success)
    assert response["status_code"] in [200, 400, 500], (
        f"Expected 200/400/500, got {response['status_code']}"
    )
    
    print(f"✓ Preservation confirmed: endpoint accepts POST requests")


def test_preservation_endpoint_requires_files():
    """
    Property 2: Preservation - Endpoint Requires Files Parameter
    
    Test that the /analyze endpoint requires the 'files' parameter.
    
    **Validates: Requirement 3.5**
    """
    # Send POST request without files
    try:
        resp = requests.post("http://127.0.0.1:8000/analyze", timeout=10)
        status_code = resp.status_code
        body = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {}
    except Exception as e:
        pytest.fail(f"Request failed: {e}")
    
    # Should return 422 Unprocessable Entity (missing required parameter)
    assert status_code == 422, (
        f"Expected 422 for missing files parameter, got {status_code}"
    )
    
    print(f"✓ Preservation confirmed: endpoint requires 'files' parameter")


if __name__ == "__main__":
    """
    Manual test runner for preservation baseline tests.
    
    To run these tests:
    1. Start the FastAPI server: uvicorn app.main:app --reload
    2. Run: python test_preservation_baseline.py
    """
    print("=" * 80)
    print("Preservation Property Tests - Baseline Behavior Capture")
    print("=" * 80)
    print()
    print("These tests capture baseline behavior that must remain unchanged.")
    print("They should PASS on unfixed code and continue to PASS after the fix.")
    print()
    print("Running tests on UNFIXED code...")
    print("=" * 80)
    print()
    
    tests = [
        ("Error: Too few images (1)", test_preservation_error_too_few_images),
        ("Error: Two images", test_preservation_error_two_images),
        ("Error: Non-image files", test_preservation_error_non_image_files),
        ("Error: Corrupted image", test_preservation_error_corrupted_image),
        ("Response: No face detected", test_preservation_response_structure_with_no_face),
        ("Validation: Order", test_preservation_validation_order),
        ("Endpoint: Accepts POST", test_preservation_endpoint_accepts_post),
        ("Endpoint: Requires files", test_preservation_endpoint_requires_files),
    ]
    
    passed = 0
    failed = 0
    
    for test_name, test_func in tests:
        print(f"Test: {test_name}")
        print("-" * 80)
        try:
            test_func()
            print()
            passed += 1
        except AssertionError as e:
            print(f"✗ FAILED: {e}")
            print()
            failed += 1
        except Exception as e:
            print(f"✗ ERROR: {e}")
            print()
            failed += 1
    
    print("=" * 80)
    print(f"RESULTS: {passed} passed, {failed} failed")
    print("=" * 80)
    print()
    
    if failed == 0:
        print("✓ All preservation tests PASSED on unfixed code")
        print("✓ Baseline behavior captured successfully")
        print()
        print("Next steps:")
        print("1. Implement the fix (change 2 lines in app/main.py)")
        print("2. Re-run these tests to verify no regressions")
        print()
        print("To run with pytest:")
        print("  pytest test_preservation_baseline.py -v")
    else:
        print("✗ Some tests failed - investigate before proceeding")
