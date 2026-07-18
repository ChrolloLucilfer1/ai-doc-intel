from app.services.document_processor import chunk_text


def test_chunk_text_splits_on_word_boundaries():
    text = " ".join(f"word{i}" for i in range(50))
    chunks = chunk_text(text, chunk_size=20, overlap=5)

    assert len(chunks) > 1
    for chunk in chunks:
        assert chunk.startswith("word")


def test_chunk_text_empty_input_returns_no_chunks():
    assert chunk_text("") == []


def test_chunk_text_short_input_returns_single_chunk():
    chunks = chunk_text("just a few words here", chunk_size=800, overlap=100)
    assert len(chunks) == 1
    assert chunks[0] == "just a few words here"


def test_chunk_text_overlap_shares_words_between_chunks():
    text = " ".join(f"w{i}" for i in range(30))
    chunks = chunk_text(text, chunk_size=10, overlap=3)

    first_tail = chunks[0].split()[-3:]
    second_head = chunks[1].split()[:3]
    assert first_tail == second_head
