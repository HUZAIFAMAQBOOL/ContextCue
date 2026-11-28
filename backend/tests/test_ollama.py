from backend.app.providers.ollama_provider import strip_thinking_text


def test_strip_thinking_text_removes_closed_and_unclosed_think_tags() -> None:
    raw = "<think>\nFirst I should consider SQL tables and keys.\n</think>\nA relational database organizes data into tables of rows and columns linked by keys."
    cleaned = strip_thinking_text(raw)
    assert "<think>" not in cleaned
    assert "First I should consider" not in cleaned
    assert cleaned.startswith("A relational database organizes data")

    raw_unclosed = "<think>Still thinking about normalization..."
    assert strip_thinking_text(raw_unclosed) == ""
