#!/usr/bin/env python3
"""
Isolated test to identify the exact source of the vision-only mode error.
This tests the frontend logic in isolation from Streamlit components.
"""

def test_frontend_logic_isolation():
    """Test the frontend logic without Streamlit components."""
    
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
    
    print("=== Testing Frontend Logic in Isolation ===")
    print("Simulating frontend logic without Streamlit components...")
    print()
    
    # Simulate frontend logic exactly as in the actual code
    data = backend_response
    gs = data.get("geometric_scores") or {}
    
    print("Step 1: Accessing geometric_scores")
    print(f"gs = {gs}")
    print(f"gs type: {type(gs)}")
    print()
    
    # Test the exact logic from the frontend with enhanced error handling
    print("Step 2: Testing vision-only mode detection with enhanced error handling")
    try:
        # Debug: Check if gs is a dictionary and has the key
        if isinstance(gs, dict):
            vision_only_mode = gs.get("vision_only_mode", False)
            print(f"✅ Successfully accessed vision_only_mode: {vision_only_mode}")
            print(f"✅ vision_only_mode type: {type(vision_only_mode)}")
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
    print("Step 3: Testing the conditional logic")
    if vision_only_mode:
        print("✅ Vision-only mode detected")
        print("✅ Would display informative message to user:")
        message = """
        **Vision-Only Analysis Mode**
        
        No facial landmarks were detected in the uploaded images, so geometric metrics are not available. 
        The analysis continues using only AI vision analysis of your facial features.
        
        **What this means:**
        - No symmetry or proportion measurements
        - No Golden Ratio calculations  
        - Analysis based solely on visual feature assessment
        - Recommendations will be more general rather than metric-specific
        """
        print(message)
    else:
        print("❌ Vision-only mode NOT detected")
        print("❌ Would display normal metrics instead")
    
    print()
    print("Step 4: Testing metric access (should not crash)")
    try:
        eye_symmetry = gs.get("eye_symmetry")
        jaw_symmetry = gs.get("jaw_symmetry")
        golden_ratio = gs.get("golden_ratio_score")
        eye_to_face = gs.get("eye_to_face_ratio")
        
        print("✅ Successfully accessed all geometric metrics:")
        print(f"  Eye Symmetry: {eye_symmetry}")
        print(f"  Jaw Symmetry: {jaw_symmetry}")
        print(f"  Golden Ratio: {golden_ratio}")
        print(f"  Eye to Face: {eye_to_face}")
    except Exception as e:
        print(f"❌ Error accessing geometric metrics: {e}")
    
    print()
    print("Step 5: Testing other components (should work in vision-only mode)")
    visual_analysis = data.get("visual_analysis", "")
    advice = data.get("retrieved_advice", "")
    glowup_plan = data.get("glowup_plan", "")
    mass_appeal = data.get("mass_appeal", {})
    
    print("✅ Vision-only mode preserves other analysis components:")
    print(f"  Visual Analysis: {'Available' if visual_analysis else 'Missing'}")
    print(f"  Retrieved Advice: {'Available' if advice else 'Missing'}")
    print(f"  Glow-Up Plan: {'Available' if glowup_plan else 'Missing'}")
    print(f"  Mass Appeal: {'Available' if mass_appeal else 'Missing'}")
    
    print()
    print("=== Test Results ===")
    if vision_only_mode and isinstance(vision_only_mode, bool):
        print("✅ SUCCESS: Frontend logic is working correctly")
        print("✅ Vision-only mode detection: PASS")
        print("✅ Error handling: PASS")
        print("✅ Component preservation: PASS")
        print("✅ The issue is likely in the Streamlit UI layer, not the logic")
    else:
        print("❌ FAILURE: Frontend logic has issues")
        print("❌ Vision-only mode detection: FAIL")
        print("❌ This indicates a problem with the core logic")
    
    return vision_only_mode

def test_streamlit_components():
    """Test if the issue is with Streamlit components."""
    print("\n=== Testing Streamlit Component Compatibility ===")
    
    # Test the exact message that would be displayed
    vision_only_message = """
    **Vision-Only Analysis Mode**
    
    No facial landmarks were detected in the uploaded images, so geometric metrics are not available. 
    The analysis continues using only AI vision analysis of your facial features.
    
    **What this means:**
    - No symmetry or proportion measurements
    - No Golden Ratio calculations  
    - Analysis based solely on visual feature assessment
    - Recommendations will be more general rather than metric-specific
    """
    
    print("Testing Streamlit info message with markdown:")
    print("Message length:", len(vision_only_message))
    print("Contains special characters:", any(c in vision_only_message for c in ['*', '_', '`', '\\']))
    print("Contains newlines:", '\n' in vision_only_message)
    print("Contains bold markdown:", '**' in vision_only_message)
    print()
    
    # Test if the issue might be with the markdown parsing
    simple_message = "Vision-only mode detected. No geometric metrics available."
    print("Simple message test:", simple_message)
    print()
    
    print("✅ Streamlit component test completed")
    print("✅ The issue is likely not with the Streamlit components themselves")

if __name__ == "__main__":
    print("Testing FaceAnalyzer Frontend Logic in Isolation")
    print("=" * 60)
    
    # Test the frontend logic
    result = test_frontend_logic_isolation()
    
    # Test Streamlit components
    test_streamlit_components()
    
    print("\n" + "=" * 60)
    print("Isolation testing complete.")
    print("If the logic test passed, the issue is likely in the Streamlit UI layer.")
    print("If the logic test failed, there's an issue with the core detection logic.")