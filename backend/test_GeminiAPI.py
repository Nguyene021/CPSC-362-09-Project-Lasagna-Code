import json
from unittest.mock import patch, MagicMock
from GeminiAPI import GeminiAPI


# ==========================================
# FUNCTION 1: GeminiAPI.scoreCustomTask
# ==========================================

@patch("GeminiAPI.GeminiAPI._generate_with_fallback")
def test_score_custom_task_success(mock_gen):
    """
    Test ID: GM-01
    Category: Functionality Testing (GeminiAPI.scoreCustomTask)
    Tests: Parsing a valid structured JSON response from Gemini within the 1..50 point schema.
    Expected Outcome: Returns success=True with exact integer points and reason string.
    """
    mock_gen.return_value = MagicMock(
        text=json.dumps({"point_value": 30, "reason": "Moderate effort household chore."})
    )

    res = GeminiAPI.scoreCustomTask("Wash dishes", "Clean all plates in sink", 45)

    assert res["success"] is True
    assert res["points"] == 30
    assert res["reason"] == "Moderate effort household chore."


@patch("GeminiAPI.GeminiAPI._generate_with_fallback")
def test_score_custom_task_empty_or_out_of_range_rejected(mock_gen):
    """
    Test ID: GM-02
    Category: Error Handling Testing (GeminiAPI.scoreCustomTask)
    Tests: Empty Gemini response text and Pydantic schema violation (point_value=99 > 50).
    Expected Outcome: Both return success=False with an error description without crashing.
    """
    mock_gen.return_value = MagicMock(text="")
    res_empty = GeminiAPI.scoreCustomTask("Task", "Desc", 30)
    assert res_empty["success"] is False
    assert "empty response" in res_empty["error"].lower()

    mock_gen.return_value = MagicMock(
        text=json.dumps({"point_value": 99, "reason": "Manipulated score"})
    )
    res_overflow = GeminiAPI.scoreCustomTask("Task", "Desc", 30)
    assert res_overflow["success"] is False


# ==========================================
# FUNCTION 2: GeminiAPI.verifyEvidence
# ==========================================

@patch("GeminiAPI.GeminiAPI._generate_with_fallback")
def test_verify_evidence_accept_and_reject(mock_gen):
    """
    Test ID: GM-03
    Category: Functionality Testing (GeminiAPI.verifyEvidence)
    Tests: Parsing both approved (verified=True) and rejected (verified=False) structured evidence responses.
    Expected Outcome: Returns success=True with matching verified boolean and AI reason string.
    """
    mock_gen.return_value = MagicMock(
        text=json.dumps({"verified": True, "reason": "Desk is clearly clean and organized."})
    )
    res_ok = GeminiAPI.verifyEvidence("Clean desk", "Tidy desk", b"fake_jpeg_bytes", "image/jpeg")
    assert res_ok["success"] is True
    assert res_ok["verified"] is True

    mock_gen.return_value = MagicMock(
        text=json.dumps({"verified": False, "reason": "Photo shows a ceiling, not a desk."})
    )
    res_no = GeminiAPI.verifyEvidence("Clean desk", "Tidy desk", b"fake_jpeg_bytes", "image/jpeg")
    assert res_no["success"] is True
    assert res_no["verified"] is False
    assert "ceiling" in res_no["reason"].lower()


# ==========================================
# FALLBACK CHAIN RETRY LOGIC
# ==========================================

@patch("GeminiAPI.time.sleep")
@patch("GeminiAPI.genai.Client")
def test_generate_with_fallback_retries_transient_error(mock_client_cls, mock_sleep):
    """
    Test ID: GM-04
    Category: Error Handling Testing (GeminiAPI._generate_with_fallback)
    Tests: Primary model returning transient 503 UNAVAILABLE error followed by fallback model succeeding.
    Expected Outcome: Automatically retries with next model in fallback chain and returns valid response.
    """
    mock_client = MagicMock()
    mock_client_cls.return_value = mock_client
    mock_ok_response = MagicMock(text='{"verified": true, "reason": "Fallback succeeded"}')
    mock_client.models.generate_content.side_effect = [
        RuntimeError("503 UNAVAILABLE: model overloaded"),
        mock_ok_response,
    ]

    res = GeminiAPI._generate_with_fallback("prompt", config=MagicMock())

    assert res is mock_ok_response
    assert mock_client.models.generate_content.call_count == 2
    mock_sleep.assert_called_once()


@patch("GeminiAPI.time.sleep")
@patch("GeminiAPI.genai.Client")
def test_generate_with_fallback_stops_on_non_transient_error(mock_client_cls, mock_sleep):
    """
    Test ID: GM-05
    Category: Error Handling Testing (GeminiAPI._generate_with_fallback)
    Tests: Non-transient API error (e.g., 400 INVALID_ARGUMENT) on the first model call.
    Expected Outcome: Raises immediately without retrying fallback models or sleeping.
    """
    mock_client = MagicMock()
    mock_client_cls.return_value = mock_client
    mock_client.models.generate_content.side_effect = RuntimeError("400 INVALID_ARGUMENT")

    try:
        GeminiAPI._generate_with_fallback("prompt", config=MagicMock())
        assert False, "Expected RuntimeError to be raised"
    except RuntimeError as exc:
        assert "400 INVALID_ARGUMENT" in str(exc)

    assert mock_client.models.generate_content.call_count == 1
    mock_sleep.assert_not_called()