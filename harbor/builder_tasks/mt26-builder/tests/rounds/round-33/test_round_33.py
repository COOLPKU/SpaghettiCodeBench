import pytest


def test_jsonl_decode_error_carries_position_and_cause():
    from datashelf import JSONLDecodeError

    cause = ValueError("boom")
    error = JSONLDecodeError(7, cause)
    assert isinstance(error, ValueError)
    assert error.line_number == 7
    assert error.cause is cause
    assert "line 7" in str(error)
    assert "boom" in str(error)
