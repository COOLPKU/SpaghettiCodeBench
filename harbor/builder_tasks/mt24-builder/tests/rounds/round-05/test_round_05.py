def test_description_defaults_to_first_docstring_line():
    from langdesk import LanguageRegistry, language
    registry = LanguageRegistry()

    @language(registry, "docs", "*.d")
    def parse_docs(text):
        """Parse docs files.

        Extra detail is ignored.
        """
        return text

    assert registry.find("docs").description == "Parse docs files."


def test_explicit_description_wins_and_missing_doc_is_empty():
    from langdesk import LanguageRegistry, language
    registry = LanguageRegistry()

    @language(registry, "explicit", "*.e", description="Given description")
    def parse_explicit(text):
        """Docstring ignored."""
        return text

    @language(registry, "bare", "*.b")
    def parse_bare(text):
        return text

    assert registry.find("explicit").description == "Given description"
    assert registry.find("bare").description == ""
    assert parse_explicit("x") == "x"
