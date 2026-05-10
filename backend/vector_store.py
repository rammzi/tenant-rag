from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma

PERSIST_DIR = "../data/chroma_db"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"


def get_embeddings():
    """Load the HuggingFace embedding model (runs locally, no API key needed)."""
    return HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )


def create_vector_store(chunks):
    """Create and persist a ChromaDB vector store from document chunks."""
    embeddings = get_embeddings()
    vectorstore = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=PERSIST_DIR,
    )
    print(f"Vector store created with {vectorstore._collection.count()} vectors")
    return vectorstore


def load_vector_store():
    """Load an existing ChromaDB vector store."""
    embeddings = get_embeddings()
    vectorstore = Chroma(
        persist_directory=PERSIST_DIR,
        embedding_function=embeddings,
    )
    print(f"Vector store loaded with {vectorstore._collection.count()} vectors")
    return vectorstore


if __name__ == "__main__":
    from document_loader import load_documents, chunk_documents

    docs = load_documents()
    chunks = chunk_documents(docs)
    vectorstore = create_vector_store(chunks)

    # Test retrieval
    query = "Can my landlord increase rent before 2 years?"
    results = vectorstore.similarity_search(query, k=3)
    print(f"\nQuery: {query}")
    for i, doc in enumerate(results):
        print(f"\nResult {i+1}:")
        print(f"  Source: {doc.metadata.get('source', 'unknown')}")
        print(f"  Content: {doc.page_content[:200]}")