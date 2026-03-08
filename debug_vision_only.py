#!/usr/bin/env python3
"""
Debug script to identify the exact issue with vision-only mode handling.
This simulates the exact frontend logic to pinpoint where the error occurs.
"""

def debug_vision_only_mode():
    """Debug the vision-only mode detection logic step by step."""
    
    # Simulate the exact backend response from test_request.py
    backend_response = {
        "geometric_scores": {
            "vision_only_mode": True,
            "note": "No geometric metrics available - using vision analysis only",
            "tri_engine_confidence": 0.0,
            "frontal_analysis": {
                "eye_symmetry": 0.0,
                "jaw_symmetry": 0.0,
                "golden_ratio_score": 0.0,
                "vertical_balance": 0.0
            }
        },
        "visual_analysis": "The AI vision analysis detected facial features but no geometric landmarks were found due to poor image quality or detection issues.",
        "retrieved_advice": "Based on visual analysis, consider improving lighting and ensuring clear facial visibility for better landmark detection.",
        "glowup_plan": "## Vision-Only Analysis Report\n\nSince no geometric metrics are available, this analysis is based solely on visual feature assessment...",
        "annotated_image_base64": "",
        "all_annotated_images": [],
        "mass_appeal": {
            "public_appeal_score": 6,
            "public_appeal_justification": "Analysis based on visual features only, without geometric precision.",
            "target_demographics": ["General audience"],
            "social_perception": "Neutral to positive based on visual features",
            "archetype_name": "Vision-Only Profile",
            "archetype_description": "Analysis conducted without precise geometric measurements"
        }
    }
    
    print("=== Debugging Vision-Only Mode Detection ===")
    print("Backend response structure:")
    print(f"Response type: {type(backend_response)}")
    print(f"Keys: {list(backend_response.keys())}")
    print()
    
    # Simulate frontend logic step by step
    data = backend_response
    print("Step 1: Accessing data")
    print(f"data type: {type(data)}")
    print(f"data keys: {list(data.keys()) if isinstance(data, dict) else 'Not a dict'}")
    print()
    
    gs = data.get("geometric_scores") or {}
    print("Step 2: Accessing geometric_scores")
    print(f"gs type: {type(gs)}")
    print(f"gs content: {gs}")
    print(f"gs is dict: {isinstance(gs, dict)}")
    print()
    
    # Test the exact logic from the frontend
    print("Step 3: Testing vision-only mode detection logic")
    try:
        # Debug: Check if gs is a dictionary and has the key
        if isinstance(gs, dict):
            vision_only_mode = gs.get("vision_only_mode", False)
            print(f"✅ Successfully accessed vision_only_mode: {vision_only_mode}")
        else:
            # If gs is not a dictionary, set to False
            vision_only_mode = False
            print(f"❌ gs is not a dict, setting vision_only_mode to: {vision_only_mode}")
    except (KeyError, AttributeError, TypeError) as e:
        # Fallback in case of any key access issues
        vision_only_mode = False
        print(f"❌ Exception caught: {e}")
        print(f"gs type: {type(gs)}")
        print(f"gs content: {gs}")
    
    print()
    print("Step 4: Final vision_only_mode value")
    print(f"vision_only_mode: {vision_only_mode}")
    print(f"Type: {type(vision_only_mode)}")
    print()
    
    # Test the conditional logic
    print("Step 5: Testing conditional logic")
    if vision_only_mode:
        print("✅ Vision-only mode detected - would display informative message")
    else:
        print("❌ Vision-only mode NOT detected - would display normal metrics")
    
    print()
    print("=== Debug Results ===")
    if vision_only_mode and gs.get("vision_only_mode") == True:
        print("✅ SUCCESS: Vision-only mode detection is working correctly")
        print("✅ The frontend should display the vision-only mode message")
    else:
        print("❌ ISSUE: Vision-only mode detection is not working")
        print("❌ This could be the source of the error")
    
    return vision_only_mode

def test_with_different_response_formats():
    """Test with different response formats to identify edge cases."""
    
    print("\n=== Testing Different Response Formats ===")
    
    # Test case 1: Normal response (should work)
    normal_response = {
        "geometric_scores": {
            "vision_only_mode": False,
            "tri_engine_confidence": 0.85,
            "frontal_analysis": {
                "eye_symmetry": 0.92,
                "jaw_symmetry": 0.88,
                "golden_ratio_score": 0.75,
                "vertical_balance": 0.81
            }
        }
    }
    
    print("Test 1: Normal response")
    gs1 = normal_response.get("geometric_scores") or {}
    try:
        if isinstance(gs1, dict):
            vision_only1 = gs1.get("vision_only_mode", False)
            print(f"✅ Normal response - vision_only_mode: {vision_only1}")
        else:
            vision_only1 = False
            print(f"❌ Normal response - gs is not dict: {type(gs1)}")
    except Exception as e:
        print(f"❌ Normal response - Exception: {e}")
    
    # Test case 2: Missing geometric_scores key
    missing_key_response = {
        "visual_analysis": "Some analysis",
        "retrieved_advice": "Some advice"
    }
    
    print("Test 2: Missing geometric_scores key")
    gs2 = missing_key_response.get("geometric_scores") or {}
    try:
        if isinstance(gs2, dict):
            vision_only2 = gs2.get("vision_only_mode", False)
            print(f"✅ Missing key - vision_only_mode: {vision_only2}")
        else:
            vision_only2 = False
            print(f"❌ Missing key - gs is not dict: {type(gs2)}")
    except Exception as e:
        print(f"❌ Missing key - Exception: {e}")
    
    # Test case 3: geometric_scores is None
    none_response = {
        "geometric_scores": None
    }
    
    print("Test 3: geometric_scores is None")
    gs3 = none_response.get("geometric_scores") or {}
    try:
        if isinstance(gs3, dict):
            vision_only3 = gs3.get("vision_only_mode", False)
            print(f"✅ None value - vision_only_mode: {vision_only3}")
        else:
            vision_only3 = False
            print(f"❌ None value - gs is not dict: {type(gs3)}")
    except Exception as e:
        print(f"❌ None value - Exception: {e}")
    
    # Test case 4: geometric_scores is empty dict
    empty_response = {
        "geometric_scores": {}
    }
    
    print("Test 4: geometric_scores is empty dict")
    gs4 = empty_response.get("geometric_scores") or {}
    try:
        if isinstance(gs4, dict):
            vision_only4 = gs4.get("vision_only_mode", False)
            print(f"✅ Empty dict - vision_only_mode: {vision_only4}")
        else:
            vision_only4 = False
            print(f"❌ Empty dict - gs is not dict: {type(gs4)}")
    except Exception as e:
        print(f"❌ Empty dict - Exception: {e}")

if __name__ == "__main__":
    print("Debugging FaceAnalyzer Vision-Only Mode Error")
    print("=" * 60)
    
    # Test the main issue
    debug_vision_only_mode()
    
    # Test edge cases
    test_with_different_response_formats()
    
    print("\n" + "=" * 60)
    print("Debugging complete. Check the output above for any issues.")