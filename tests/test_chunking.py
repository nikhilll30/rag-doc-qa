from langchain_text_splitters import RecursiveCharacterTextSplitter


def test_chunking_splits_long_text():
    splitter = RecursiveCharacterTextSplitter(chunk_size=100, chunk_overlap=20)
    text = "word " * 200  # 1000 chars
    chunks = splitter.split_text(text)
    assert len(chunks) > 1
    for chunk in chunks:
        assert len(chunk) <= 100


def test_chunking_preserves_short_text():
    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
    text = "This is a short document."
    chunks = splitter.split_text(text)
    assert len(chunks) == 1
    assert chunks[0] == text


def test_chunk_overlap():
    splitter = RecursiveCharacterTextSplitter(chunk_size=50, chunk_overlap=10)
    text = "A" * 30 + " " + "B" * 30 + " " + "C" * 30
    chunks = splitter.split_text(text)
    assert len(chunks) >= 2
