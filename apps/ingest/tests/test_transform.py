"""Unit tests for the transform step."""
import pytest

from nimbus_ingest.transform import chunk_document, clean_markdown, split_sections


def test_glossary_tooltip_keeps_visible_text():
    raw = 'A cluster has {{< glossary_tooltip text="worker nodes" term_id="node" >}}.'
    assert clean_markdown(raw) == "A cluster has worker nodes."


def test_glossary_tooltip_without_text_uses_term_id():
    raw = '{{< glossary_tooltip term_id="pod" >}} runs containers.'
    assert clean_markdown(raw) == "pod runs containers."


def test_shortcodes_and_comments_are_removed_but_content_kept():
    raw = "<!-- overview -->\n{{< note >}}\nImportant text.\n{{< /note >}}"
    assert clean_markdown(raw) == "Important text."


def test_links_keep_only_their_text():
    assert clean_markdown("See [Pods](/docs/pods/) now.") == "See Pods now."


def test_sections_split_at_headings():
    text = "Intro text.\n\n## First\nBody one.\n\n### Second\nBody two."
    assert split_sections(text) == [
        ("", "Intro text."),
        ("First", "Body one."),
        ("Second", "Body two."),
    ]


def test_code_comment_is_not_treated_as_heading():
    text = "## Real heading\nrun this:\n# a shell comment\nkubectl get pods"
    sections = split_sections(text)
    assert len(sections) == 1
    assert sections[0][0] == "Real heading"


def test_chunks_respect_max_words_and_overlap():
    words = " ".join(f"w{i}" for i in range(500))
    chunks = chunk_document("Doc", words, max_words=200, overlap=40)
    assert [c.word_count for c in chunks] == [200, 200, 180]
    first_words = chunks[0].content.split()[-40:]
    second_words = chunks[1].content.split()[1:41]
    assert first_words == second_words


def test_chunk_content_starts_with_title_and_heading():
    chunks = chunk_document("Deployments", "## Rolling Back\nUse the flag.")
    assert chunks[0].content.startswith("Deployments > Rolling Back")


def test_overlap_must_be_smaller_than_chunk_size():
    with pytest.raises(ValueError):
        chunk_document("Doc", "some text", max_words=50, overlap=50)