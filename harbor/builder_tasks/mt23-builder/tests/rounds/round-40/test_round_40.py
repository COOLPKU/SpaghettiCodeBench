import pytest


def test_syntax_errors_report_line_and_column():
    from entitydsl import parse

    with pytest.raises(ValueError, match="line 2"):
        parse("entity P {}\nentity")
