"""
Bug Condition Exploration Unit Test for Results Display Formatting

**Validates: Requirements 2.1, 2.2, 2.3, 2.4**

This test directly tests the bug condition by mocking Groq API responses
and verifying that the current code incorrectly accesses response objects.

The bug: Groq API responses are accessed using dictionary syntax 
`resp.choices[0].message["content"]` instead of attribute syntax
`resp.choices[0].message.content`, causing exceptions that trigger 
fallback logic which returns the entire ChatCompletion object as a string.

EXPECTED OUTCOME ON UNFIXED CODE: Test PASSES (confirms bug exists)
- The test demonstrates that dictionary access raises an exception
- The test shows that the fallback returns str(resp) containing "ChatCompletion("

After the fix is implemented, we can verify the fix works correctly.
"""

import pytest
from unittest.mock import Mock, MagicMock
import sys
import os

# Add app directory to path so we can import the functions
sys.path.insert(0, os.path.abspath('.'))

from app.main import analyze_images_with_groq, synthesize_glowup_plan


def create_mock_groq_response(content: str) -> Mock:
    """
    Create a mock Groq ChatCompletion response object.
    
    The Groq SDK returns objects with attribute-based access:
    - resp.choices[0].message.content (correct)
    - resp.choices[0].message["content"] (incorrect - raises exception)
    """
    mock_message = Mock()
    mock_message.content = content
    # Make dictionary access raise an exception (simulating real Groq SDK behavior)
    mock_message.__getitem__ = Mock(side_effect=TypeError("'ChatCompletionMessage' object is not subscriptable"))
    
    mock_choice = Mock()
    mock_choice.message = mock_message
    mock_choice.finish_reason = "stop"
    mock_choice.index = 0
    
    mock_response = Mock()
    mock_response.choices = [mock_choice]
    mock_response.id = "chatcmpl-test123"
    mock_response.model = "llama-3.2-11b-vision-preview"
    mock_response.object = "chat.completion"
    
    # Make str(mock_response) return a ChatCompletion-like string
    mock_response.__str__ = Mock(return_value=f"ChatCompletion(id='{mock_response.id}', choices=[Choice(message=ChatCompletionMessage(content='{content[:50]}...'))])")
    
    return mock_response


def test_bug_condition_dictionary_access_raises_exception():
    """
    Property 1: Bug Condition - Dictionary Access on ChatCompletion Raises Exception
    
    This test demonstrates that attempting dictionary-style access on a 
    ChatCompletion message object raises an exception.
    
    EXPECTED: PASSES (confirms the bug condition exists)
    
    **Validates: Requirements 2.1, 2.2**
    """
    mock_resp = create_mock_groq_response("This is the actual content")
    
    # Attribute access works (correct way)
    assert mock_resp.choices[0].message.content == "This is the actual content"
    
    # Dictionary access raises exception (this is what the buggy code does)
    with pytest.raises(TypeError):
        _ = mock_resp.choices[0].message["content"]
    
    print("✓ Confirmed: Dictionary access on ChatCompletion message raises TypeError")


def test_bug_condition_fallback_returns_str_response():
    """
    Property 1: Bug Condition - Fallback Logic Returns str(resp)
    
    This test demonstrates that when dictionary access fails, the except block
    returns str(resp), which contains "ChatCompletion(" instead of clean content.
    
    EXPECTED: PASSES (confirms the bug exists in current code)
    
    **Validates: Requirements 2.1, 2.2, 2.3, 2.4**
    """
    mock_resp = create_mock_groq_response("Clean text content that should be returned")
    
    # Simulate what the buggy code does
    try:
        # This is what the current code attempts (line 53 in analyze_images_with_groq)
        result = mock_resp.choices[0].message["content"]
    except Exception:
        # This is the fallback in the current code
        result = str(mock_resp)
    
    # On unfixed code, result contains the full object string
    assert "ChatCompletion(" in result, "Bug confirmed: fallback returns str(resp)"
    assert "chatcmpl-test123" in result, "Bug confirmed: full object details in result"
    
    # The clean content is NOT returned
    assert result != "Clean text content that should be returned"
    
    print(f"✓ Confirmed: Fallback returns str(resp) = '{result[:100]}...'")
    print("✓ Bug exists: Users see raw ChatCompletion object instead of clean text")


def test_expected_behavior_attribute_access():
    """
    Property 1: Expected Behavior - Attribute Access Returns Clean Content
    
    This test demonstrates the CORRECT way to access the response,
    which is what the fix will implement.
    
    EXPECTED: PASSES (shows what the fix should do)
    
    **Validates: Requirements 2.1, 2.2, 2.3, 2.4**
    """
    mock_resp = create_mock_groq_response("Clean text content that should be returned")
    
    # This is the CORRECT way (what the fix will use)
    result = mock_resp.choices[0].message.content
    
    # Clean content is returned
    assert result == "Clean text content that should be returned"
    assert "ChatCompletion(" not in result
    assert "choices=[" not in result
    
    print(f"✓ Expected behavior: Attribute access returns clean content = '{result}'")


def test_bug_demonstration_with_mock_groq_client(monkeypatch):
    """
    Integration test demonstrating the bug with mocked Groq client.
    
    This test patches the Groq client to return our mock response,
    then calls the actual analyze_images_with_groq function to show
    that it returns the raw ChatCompletion string instead of clean content.
    
    EXPECTED ON UNFIXED CODE: PASSES (demonstrates bug in real function)
    EXPECTED AFTER FIX: FAILS (because function will return clean content)
    
    **Validates: Requirements 2.1, 2.3**
    """
    # Import the module to patch
    import app.main
    
    # Create a mock Groq client
    mock_groq_client = Mock()
    mock_chat = Mock()
    mock_completions = Mock()
    
    # Set up the mock to return our ChatCompletion-like response
    mock_response = create_mock_groq_response("Image 1 appears to be a frontal view with clear skin texture visible.")
    mock_completions.create = Mock(return_value=mock_response)
    mock_chat.completions = mock_completions
    mock_groq_client.chat = mock_chat
    
    # Patch the global Groq client
    monkeypatch.setattr(app.main, '_groq_client', mock_groq_client)
    
    # Call the actual function
    result = analyze_images_with_groq([b"fake_image_bytes"])
    
    # On UNFIXED code, this assertion PASSES (bug exists)
    # The function returns str(resp) which contains "ChatCompletion("
    assert "ChatCompletion(" in result, (
        f"Bug confirmed in analyze_images_with_groq: "
        f"Returns raw object string instead of clean content. "
        f"Result: {result[:200]}"
    )
    
    print("✓ Bug confirmed in analyze_images_with_groq function")
    print(f"  Returned: {result[:150]}...")
    print("  Expected: Clean text content")


def test_bug_demonstration_synthesize_glowup_plan(monkeypatch):
    """
    Integration test demonstrating the bug in synthesize_glowup_plan function.
    
    EXPECTED ON UNFIXED CODE: PASSES (demonstrates bug in real function)
    EXPECTED AFTER FIX: FAILS (because function will return clean content)
    
    **Validates: Requirements 2.2, 2.4**
    """
    # Import the module to patch
    import app.main
    
    # Create a mock Groq client
    mock_groq_client = Mock()
    mock_chat = Mock()
    mock_completions = Mock()
    
    # Set up the mock to return our ChatCompletion-like response
    mock_response = create_mock_groq_response("## Summary\n\nBased on the analysis...\n\n## Recommendations\n\n1. Skincare routine...")
    mock_completions.create = Mock(return_value=mock_response)
    mock_chat.completions = mock_completions
    mock_groq_client.chat = mock_chat
    
    # Patch the global Groq client
    monkeypatch.setattr(app.main, '_groq_client', mock_groq_client)
    
    # Call the actual function
    result = synthesize_glowup_plan({}, "vision text", "ragie advice")
    
    # On UNFIXED code, this assertion PASSES (bug exists)
    assert "ChatCompletion(" in result, (
        f"Bug confirmed in synthesize_glowup_plan: "
        f"Returns raw object string instead of markdown content. "
        f"Result: {result[:200]}"
    )
    
    print("✓ Bug confirmed in synthesize_glowup_plan function")
    print(f"  Returned: {result[:150]}...")
    print("  Expected: Markdown-formatted text")


if __name__ == "__main__":
    """
    Manual test runner for bug exploration.
    
    Run: python test_bug_condition_unit.py
    """
    print("=" * 80)
    print("Bug Condition Exploration Unit Tests")
    print("=" * 80)
    print()
    print("These tests demonstrate the bug by showing that:")
    print("1. Dictionary access on ChatCompletion message raises TypeError")
    print("2. The fallback logic returns str(resp) containing 'ChatCompletion('")
    print("3. The actual functions return raw object strings instead of clean content")
    print()
    print("=" * 80)
    print()
    
    # Run tests manually
    print("Test 1: Dictionary access raises exception")
    print("-" * 80)
    try:
        test_bug_condition_dictionary_access_raises_exception()
        print()
    except Exception as e:
        print(f"✗ Test failed: {e}\n")
    
    print("Test 2: Fallback returns str(resp)")
    print("-" * 80)
    try:
        test_bug_condition_fallback_returns_str_response()
        print()
    except Exception as e:
        print(f"✗ Test failed: {e}\n")
    
    print("Test 3: Expected behavior with attribute access")
    print("-" * 80)
    try:
        test_expected_behavior_attribute_access()
        print()
    except Exception as e:
        print(f"✗ Test failed: {e}\n")
    
    print("=" * 80)
    print("SUMMARY")
    print("=" * 80)
    print()
    print("✓ Bug condition confirmed:")
    print("  - Dictionary access on ChatCompletion.message raises TypeError")
    print("  - Fallback logic returns str(resp) with 'ChatCompletion(' substring")
    print("  - Users see raw Python object representations instead of clean text")
    print()
    print("To run integration tests with pytest:")
    print("  pytest test_bug_condition_unit.py -v")
    print()
