#!/usr/bin/env python3
"""
Debug script to identify the exact source of the 500 Internal Server Error.
This simulates the exact backend processing to pinpoint where the error occurs.
"""

import os
import sys
sys.path.insert(0, 'app')

# Import the main module to test the functions directly
import main

def debug_backend_processing():
    """Debug the backend processing step by step."""
    print("=== Debugging Backend Processing ===")
    print()
    
    # Test 1: Check if the main module imports correctly
    print("Test 1: Module imports")
    try:
        import tri_engine_analysis
        print("✅ tri_engine_analysis imported successfully")
    except Exception as e:
        print(f"❌ tri_engine_analysis import failed: {e}")
        return
    
    try:
        import groq
        print("✅ groq imported successfully")
    except Exception as e:
        print(f"❌ groq import failed: {e}")
        return
    
    try:
        import ragie
        print("✅ ragie imported successfully")
    except Exception as e:
        print(f"❌ ragie import failed: {e}")
        return
    
    print()
    
    # Test 2: Check environment variables
    print("Test 2: Environment variables")
    groq_key = os.getenv("GROQ_API_KEY")
    ragie_key = os.getenv("RAGIE_API_KEY")
    
    if groq_key:
        print("✅ GROQ_API_KEY is set")
    else:
        print("❌ GROQ_API_KEY is not set")
    
    if ragie_key:
        print("✅ RAGIE_API_KEY is set")
    else:
        print("❌ RAGIE_API_KEY is not set")
    
    print()
    
    # Test 3: Check if clients can be initialized
    print("Test 3: Client initialization")
    try:
        _groq_client = groq.Client(api_key=groq_key)
        print("✅ Groq client initialized successfully")
    except Exception as e:
        print(f"❌ Groq client initialization failed: {e}")
        return
    
    try:
        _ragie_client = ragie.Ragie(auth=ragie_key)
        print("✅ Ragie client initialized successfully")
    except Exception as e:
        print(f"❌ Ragie client initialization failed: {e}")
        return
    
    print()
    
    # Test 4: Test vision-only mode detection logic
    print("Test 4: Vision-only mode detection logic")
    test_metrics = {
        "vision_only_mode": True,
        "note": "No geometric metrics available - using vision analysis only",
        "tri_engine_confidence": 0.0,
        "frontal_analysis": {
            "eye_symmetry": 0.0,
            "jaw_symmetry": 0.0,
            "golden_ratio_score": 0.0,
            "vertical_balance": 0.0
        }
    }
    
    # Test the exact logic from synthesize_glowup_plan
    vision_only = False
    try:
        # Ensure metrics is a dictionary and has the key
        if test_metrics and isinstance(test_metrics, dict):
            vision_only = bool(test_metrics.get("vision_only_mode", False))
        else:
            vision_only = False
    except Exception as e:
        # Fallback in case of any key access issues
        vision_only = False
        print(f"❌ Exception caught: {e}")
    
    print(f"✅ Vision-only mode detected: {vision_only}")
    print(f"✅ Type: {type(vision_only)}")
    print()
    
    # Test 5: Test the synthesize_glowup_plan function
    print("Test 5: synthesize_glowup_plan function")
    try:
        vision_text = "Test vision analysis text"
        ragie_advice = "Test ragie advice"
        result = main.synthesize_glowup_plan(test_metrics, vision_text, ragie_advice)
        print("✅ synthesize_glowup_plan executed successfully")
        print(f"✅ Result type: {type(result)}")
        print(f"✅ Result length: {len(result) if isinstance(result, str) else 'N/A'}")
    except Exception as e:
        print(f"❌ synthesize_glowup_plan failed: {e}")
        import traceback
        traceback.print_exc()
        return
    
    print()
    print("=== All tests passed! ===")
    print("The backend processing should work correctly.")

if __name__ == "__main__":
    debug_backend_processing()