import os
from langchain_community.document_loaders import PyMuPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter


def load_documents(docs_dir: str = "../docs"):
    """Load all PDFs from the docs directory."""
    documents = []
    for filename in os.listdir(docs_dir):
        if filename.endswith(".pdf"):
            filepath = os.path.join(docs_dir, filename)
            loader = PyMuPDFLoader(filepath)
            documents.extend(loader.load())
            print(f"Loaded: {filename} ({len(loader.load())} pages)")
    print(f"\nTotal documents loaded: {len(documents)}")
    return documents


def chunk_documents(documents, chunk_size=500, chunk_overlap=100):
    """Split documents into chunks for embedding."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ".", " "],
        length_function=len,
    )
    chunks = splitter.split_documents(documents)
    print(f"Created {len(chunks)} chunks from {len(documents)} documents")
    return chunks


if __name__ == "__main__":
    docs = load_documents()
    chunks = chunk_documents(docs)
    print(f"\nSample chunk:\n{chunks[0].page_content[:200]}")
    print(f"Metadata: {chunks[0].metadata}")