# TenantRAG — Dubai Rental Law AI Assistant

An AI-powered legal assistant that answers questions about Dubai tenancy law using Retrieval-Augmented Generation (RAG). Built with LangChain, ChromaDB, Ollama, FastAPI, and React. Runs entirely on local infrastructure with zero cloud dependency.

![TenantRAG Demo](docs/screenshots/demo.png)

---

## Problem

Tenants in Dubai frequently face disputes over rent increases, eviction notices, security deposits, and maintenance obligations. Most tenants don't read the legal documents governing their rights, and legal consultations are expensive. TenantRAG makes UAE rental law accessible by allowing anyone to ask questions in plain English and receive grounded, cited answers from the actual legislation.

---

## Architecture

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│  React UI   │────▶│  FastAPI API  │────▶│   Ollama    │
│  (Port 3000)│◀────│  (Port 8000)  │◀────│ (llama3.2)  │
└─────────────┘     └──────┬───────┘     └─────────────┘
                           │
                    ┌──────▼───────┐
                    │   LangChain   │
                    │   RAG Chain   │
                    └──────┬───────┘
                           │
                    ┌──────▼───────┐
                    │   ChromaDB    │
                    │ Vector Store  │
                    │ (791 chunks)  │
                    └──────────────┘
```

### How It Works

1. **Document Ingestion**: UAE rental law PDFs are loaded, split into 500-token chunks with 100-token overlap using LangChain's `RecursiveCharacterTextSplitter`
2. **Embedding**: Each chunk is embedded using HuggingFace's `all-MiniLM-L6-v2` model (runs locally, no API key needed)
3. **Vector Storage**: Embeddings are stored in ChromaDB for fast similarity search
4. **Query Processing**: User questions are embedded and matched against the vector store to retrieve the 4 most relevant legal provisions
5. **Answer Generation**: Retrieved chunks are injected into a prompt template and sent to Ollama (llama3.2:1b) which generates a grounded, cited answer
6. **Scope Filtering**: A Python keyword filter rejects off-topic questions before they reach the LLM, ensuring fast rejection with zero compute waste

---

## Legal Documents Indexed

| Document | Description | Pages |
|----------|-------------|-------|
| Law No. 26 of 2007 | Primary tenancy law regulating landlord-tenant relationships in Dubai | 10 |
| Law No. 33 of 2008 | Amendment to Law No. 26, updating eviction and rent increase provisions | 6 |
| Real Estate Legislation Compilation | Comprehensive compilation of Dubai real estate regulations | 149 |
| Dubai Land Department Tenancy Guide | Official tenant guide covering rights, obligations, and dispute resolution | 42 |

**Total**: 207 pages → 791 knowledge chunks

---

## Security

This project implements production-grade security measures:

- **Input Sanitization**: All queries validated for length (3-500 chars), stripped of whitespace, and checked for empty input
- **Rate Limiting**: 20 requests per 60 seconds per IP address to prevent API abuse
- **File Upload Validation**: Extension check, filename sanitization (path traversal prevention), file size limit (10MB), and PDF magic byte verification
- **CORS Lockdown**: Only localhost origins permitted, no wildcard access
- **HTTP Method Restriction**: Only GET and POST allowed
- **Error Message Sanitization**: Internal errors return generic messages, never expose stack traces
- **Trusted Host Middleware**: Only localhost can access the API server
- **Filename Collision Handling**: Duplicate uploads get hash suffixes instead of overwriting existing documents
- **Scope Filtering**: Off-topic queries are rejected at the application layer before reaching the LLM

---

## Quick Start

### Prerequisites

1. **Python 3.10+** — Download from [python.org](https://python.org). During installation, check "Add Python to PATH".
2. **Node.js 18+** — Download from [nodejs.org](https://nodejs.org). Install the LTS version.
3. **Ollama** — Download from [ollama.com/download](https://ollama.com/download). Install it and launch the application once so it runs in the background. You should see the Ollama icon in your system tray.

### Setup

```bash
# 1. Clone the repo
git clone https://github.com/rammzi/tenant-rag.git
cd tenant-rag

# 2. Pull the AI model (requires Ollama running in the background)
ollama pull llama3.2:1b

# 3. Install all dependencies and build vector database
npm run setup

# 4. Start the application
npm start
```

> **Note**: Step 2 downloads a 1.3GB language model. This only happens once. Make sure Ollama is installed and running before executing the pull command. If `ollama` is not recognized in your terminal, restart your terminal after installing Ollama or launch the Ollama app from your Start Menu first.

The app launches both the FastAPI backend (port 8000) and React frontend (port 3000) in a single terminal. Open `http://localhost:3000` to start asking questions.

---

## Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **LLM** | Ollama (llama3.2:1b) | Local language model inference, zero cloud dependency |
| **RAG Framework** | LangChain | Document loading, chunking, retrieval chain orchestration |
| **Vector Database** | ChromaDB | Embedding storage and similarity search |
| **Embeddings** | HuggingFace (all-MiniLM-L6-v2) | Local text embedding, no API key required |
| **Backend API** | FastAPI | REST API with automatic OpenAPI docs, request validation |
| **Frontend** | React + TypeScript + Tailwind CSS | Responsive chat interface with chat history |
| **Build Tool** | Vite | Fast frontend development and bundling |
| **Process Manager** | Concurrently | Single command to run both servers |

---

## Project Structure

```
tenant-rag/
├── backend/
│   ├── main.py              # FastAPI server with security middleware
│   ├── rag_chain.py          # LangChain RAG pipeline with scope filtering
│   ├── vector_store.py       # ChromaDB embedding and retrieval
│   ├── document_loader.py    # PDF ingestion and chunking pipeline
│   ├── requirements.txt      # Python dependencies
│   └── .env                  # Environment configuration
├── frontend/
│   ├── src/
│   │   ├── App.tsx           # Main chat interface with sidebar
│   │   └── index.css         # Tailwind CSS imports
│   ├── package.json          # Frontend dependencies
│   └── vite.config.ts        # Vite config with API proxy
├── docs/                     # UAE rental law PDF documents
├── data/
│   └── chroma_db/            # Persisted vector database
├── package.json              # Root scripts (setup, start)
└── README.md
```

---

## API Endpoints

### `GET /`
Health check endpoint.

**Response:**
```json
{"status": "running", "service": "TenantRAG API"}
```

### `POST /query`
Ask a question about Dubai rental law.

**Request:**
```json
{"question": "Can my landlord increase rent before 2 years?"}
```

**Response:**
```json
{
  "answer": "According to Article 9 and Decree No. 43 of 2013, your landlord can only increase the rent after two years have passed since the original contractual relationship was established.",
  "sources": [
    {
      "content": "...",
      "source": "Law No. (26) of 2007",
      "page": 3
    }
  ]
}
```

### `POST /upload`
Upload a new PDF document to expand the knowledge base.

**Request:** Multipart form data with PDF file (max 10MB).

**Response:**
```json
{
  "message": "Document 'new_regulation.pdf' uploaded and indexed successfully",
  "chunks_created": 850
}
```

---

## Features

- **Chat Interface**: Clean, responsive chat UI that works on desktop and mobile
- **Chat History**: Sidebar with conversation history, create new chats, delete old ones
- **Suggested Questions**: Pre-built questions to get started quickly
- **Source Citations**: Every answer includes collapsible source references with document name and page number
- **Scope Filtering**: Off-topic questions are rejected instantly without wasting LLM compute
- **Document Upload**: Add new legal documents to expand the knowledge base
- **Fully Local**: Runs entirely on your machine, no API keys, no cloud services, no data leaves your device
- **One Click Start**: Single `npm start` command launches the entire stack

---

## Example Queries

| Question | Coverage |
|----------|----------|
| Can my landlord increase rent before 2 years? | Rent increases (Art. 9, Decree 43/2013) |
| What happens if I don't pay rent for 30 days? | Non-payment eviction (Art. 25) |
| Can my landlord evict me to sell the property? | Eviction grounds (Art. 25) |
| How much notice is required before eviction? | Notice periods (Art. 25) |
| Can I sublet my apartment in Dubai? | Subletting rules (Art. 25) |
| What are my rights if my landlord won't do maintenance? | Maintenance obligations (Art. 15-17) |

---

## Development

### Run Backend Only
```bash
cd backend
venv\Scripts\activate      # Windows
source venv/bin/activate   # Mac/Linux
uvicorn main:app --reload --port 8000
```

### Run Frontend Only
```bash
cd frontend
npm run dev
```

### API Documentation
With the backend running, visit `http://localhost:8000/docs` for the interactive Swagger UI.

---

## Environment Variables

Create `backend/.env`:

```env
OLLAMA_MODEL=llama3.2:1b
ENV=development
```

| Variable | Default | Description |
|----------|---------|-------------|
| `OLLAMA_MODEL` | `llama3.2:1b` | Ollama model to use for inference |
| `ENV` | `development` | Set to `production` to disable Swagger docs |

---

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/new-feature`)
3. Commit your changes (`git commit -m 'Add new feature'`)
4. Push to the branch (`git push origin feature/new-feature`)
5. Open a Pull Request

---

## License

MIT License. See [LICENSE](LICENSE) for details.

---

## Disclaimer

TenantRAG provides general legal information based on UAE rental laws. This is **not legal advice**. For specific legal matters, please consult a qualified legal professional licensed to practice in the UAE.

---

## Author

**Saad Mueen**
- LinkedIn: [linkedin.com/in/saadmueen](https://linkedin.com/in/saadmueen)
- GitHub: [github.com/rammzi](https://github.com/rammzi)
