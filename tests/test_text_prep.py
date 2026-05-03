from src.text_prep import chunk_text, normalize_text


def test_normalize_text_collapses_whitespace() -> None:
    text = "Hello   world\r\n\r\n\r\nNext"
    assert normalize_text(text) == "Hello world\n\nNext"


def test_chunk_text_produces_non_empty_chunks() -> None:
    text = "A " * 5000
    chunks = chunk_text(text, chunk_size=500, chunk_overlap=50)
    assert len(chunks) > 1
    assert all(c.strip() for c in chunks)

