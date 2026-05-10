import os
from dotenv import load_dotenv
from langchain_ollama import OllamaLLM
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough
from vector_store import load_vector_store

load_dotenv()

OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:1b")

PROMPT_TEMPLATE = """You are TenantRAG, a helpful legal assistant specializing in Dubai rental and tenancy law.
Answer the user's question using the legal provisions provided in the context below.
Always cite the specific law, article number, and decree when available.
If the context does not contain enough information to answer, say "I could not find a specific provision addressing this question in the available legal documents."
Keep your answer clear, concise, and in plain English that a non-lawyer can understand.

Context:
{context}

Question: {question}

Answer:"""

OFF_TOPIC_RESPONSE = "I can only help with questions about Dubai rental and tenancy law. Try asking about rent increases, eviction rules, lease contracts, security deposits, maintenance obligations, or tenant rights in Dubai."

RENTAL_KEYWORDS = [
    "rent", "tenant", "landlord", "lease", "evict", "eviction", "deposit",
    "maintenance", "contract", "property", "rera", "ejari", "notice",
    "increase", "pay", "payment", "dwelling", "flat", "apartment",
    "villa", "accommodation", "housing", "occupant", "sublease", "sublet",
    "renewal", "terminate", "termination", "dispute", "cheque", "rental",
    "move out", "move in", "kick out", "rights", "obligations", "law",
    "legal", "dubai", "uae", "dld", "land department",
]


def is_rental_question(question: str) -> bool:
    question_lower = question.lower().strip()
    if len(question_lower) < 10:
        return False
    return any(keyword in question_lower for keyword in RENTAL_KEYWORDS)


def format_docs(docs):
    return "\n\n".join(doc.page_content for doc in docs)


# Load once at module level
_llm = OllamaLLM(
    model=OLLAMA_MODEL,
    temperature=0.1,
)

_vectorstore = load_vector_store()
_retriever = _vectorstore.as_retriever(
    search_type="similarity",
    search_kwargs={"k": 4},
)

_prompt = PromptTemplate(
    template=PROMPT_TEMPLATE,
    input_variables=["context", "question"],
)

_chain = (
    {"context": _retriever | format_docs, "question": RunnablePassthrough()}
    | _prompt
    | _llm
    | StrOutputParser()
)


def query(question: str):
    if not is_rental_question(question):
        return {"answer": OFF_TOPIC_RESPONSE, "sources": []}

    answer = _chain.invoke(question)
    source_docs = _retriever.invoke(question)

    sources = []
    seen = set()
    for doc in source_docs:
        source_key = f"{doc.metadata.get('source', '')}-{doc.metadata.get('page', '')}"
        if source_key not in seen:
            seen.add(source_key)
            sources.append({
                "content": doc.page_content[:300],
                "source": doc.metadata.get("source", "unknown"),
                "page": doc.metadata.get("page", "unknown"),
            })

    return {"answer": answer, "sources": sources}


if __name__ == "__main__":
    test_questions = [
        "Can my landlord increase rent before 2 years?",
        "What happens if I don't pay rent for 30 days?",
        "tell me the eviction rules",
        "ok",
        "What is the weather today?",
        "hello",
    ]

    for q in test_questions:
        print(f"\n{'='*60}")
        print(f"Q: {q}")
        print(f"{'='*60}")
        result = query(q)
        print(f"\nA: {result['answer']}")
        if result["sources"]:
            print(f"\nSources:")
            for s in result["sources"]:
                print(f"  - {s['source']} (page {s['page']})")