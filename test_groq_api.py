#!/usr/bin/env python3
"""
Test script to check if the Groq API calls are working correctly.
This tests the actual API calls that might be causing the 500 error.
"""

import os
import sys
sys.path.insert(0, 'app')

import groq
import ragie

def test_groq_api():
    """Test Groq API connectivity and functionality."""
    print("=== Testing Groq API ===")
    print()
    
    # Test 1: Check if Groq client can be created
    print("Test 1: Groq client creation")
    try:
        groq_client = groq.Client(api_key=os.getenv("GROQ_API_KEY"))
        print("✅ Groq client created successfully")
    except Exception as e:
        print(f"❌ Groq client creation failed: {e}")
        return False
    
    # Test 2: Test a simple API call
    print("Test 2: Simple Groq API call")
    try:
        response = groq_client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": "Hello, this is a test."}],
        )
        print("✅ Simple Groq API call successful")
        print(f"✅ Response: {response.choices[0].message.content[:50]}...")
    except Exception as e:
        print(f"❌ Simple Groq API call failed: {e}")
        return False
    
    print()
    return True

def test_ragie_api():
    """Test Ragie API connectivity and functionality."""
    print("=== Testing Ragie API ===")
    print()
    
    # Test 1: Check if Ragie client can be created
    print("Test 1: Ragie client creation")
    try:
        ragie_client = ragie.Ragie(auth=os.getenv("RAGIE_API_KEY"))
        print("✅ Ragie client created successfully")
    except Exception as e:
        print(f"❌ Ragie client creation failed: {e}")
        return False
    
    # Test 2: Test a simple API call
    print("Test 2: Simple Ragie API call")
    try:
        result = ragie_client.retrievals.retrieve(
            request={
                "query": "test query",
                "top_k": 1,
            }
        )
        print("✅ Simple Ragie API call successful")
        print(f"✅ Result type: {type(result)}")
    except Exception as e:
        print(f"❌ Simple Ragie API call failed: {e}")
        return False
    
    print()
    return True

def test_full_pipeline():
    """Test the full pipeline with mock data."""
    print("=== Testing Full Pipeline ===")
    print()
    
    # Import the main module functions
    import main
    
    # Test vision analysis function
    print("Test 1: analyze_images_with_groq")
    try:
        # Create mock image bytes (empty bytes for testing)
        mock_images = [b"test", b"test", b"test"]
        result = main.analyze_images_with_groq(mock_images)
        print("✅ analyze_images_with_groq executed successfully")
        print(f"✅ Result type: {type(result)}")
    except Exception as e:
        print(f"❌ analyze_images_with_groq failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Test advice retrieval function
    print("Test 2: retrieve_advice_from_ragie")
    try:
        vision_description = "Test vision description"
        result = main.retrieve_advice_from_ragie(vision_description)
        print("✅ retrieve_advice_from_ragie executed successfully")
        print(f"✅ Result type: {type(result)}")
    except Exception as e:
        print(f"❌ retrieve_advice_from_ragie failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Test glowup plan synthesis function
    print("Test 3: synthesize_glowup_plan")
    try:
        metrics = {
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
        vision_text = "Test vision analysis"
        ragie_advice = "Test ragie advice"
        result = main.synthesize_glowup_plan(metrics, vision_text, ragie_advice)
        print("✅ synthesize_glowup_plan executed successfully")
        print(f"✅ Result type: {type(result)}")
        print(f"✅ Result length: {len(result) if isinstance(result, str) else 'N/A'}")
    except Exception as e:
        print(f"❌ synthesize_glowup_plan failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    print()
    print("=== All pipeline tests passed! ===")
    return True

if __name__ == "__main__":
    print("Testing API Connectivity and Pipeline")
    print("=" * 50)
    print()
    
    # Test Groq API
    groq_success = test_groq_api()
    
    # Test Ragie API
    ragie_success = test_ragie_api()
    
    # Test full pipeline
    pipeline_success = test_full_pipeline()
    
    print("=" * 50)
    if groq_success and ragie_success and pipeline_success:
        print("🎉 ALL TESTS PASSED!")
        print("The APIs and pipeline are working correctly.")
        print("The 500 error is likely due to image processing issues, not API connectivity.")
    else:
        print("❌ Some tests failed.")
        print("There may be API connectivity issues causing the 500 error.")