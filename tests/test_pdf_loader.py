import types

import src.pdf_loader as pdf_loader


def test_extract_pdf_text_joins_pages(monkeypatch) -> None:
    class _Doc(types.SimpleNamespace):
        pass

    class _FakeLoader:
        def __init__(self, _path: str) -> None:
            pass

        def load(self):
            return [_Doc(page_content="Page1"), _Doc(page_content="Page2")]

    monkeypatch.setattr(pdf_loader, "PyMuPDFLoader", _FakeLoader)
    text = pdf_loader.extract_pdf_text("dummy.pdf")
    assert "Page1" in text and "Page2" in text

