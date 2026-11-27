# 📚 Arabic RAG Assistant — الحملة الفرنسية وخروج الفرنسيين من مصر

## 1. Overview

A fully local **Retrieval-Augmented Generation (RAG)** question-answering assistant built around the historical book *"الحملة الفرنسية وخروج الفرنسيين من مصر"* (*The French Expedition and the Departure of the French from Egypt*) by Mohamed Fouad Shukri.

The system retrieves relevant Arabic passages via dense semantic search and generates answers grounded **only** in the book, with exact chapter and page citations. Questions outside the book's domain are refused instead of hallucinated.

---

## 2. Architecture Diagram

```text
┌─────────────────────┐      POST /query       ┌──────────────────────┐
│   Streamlit UI      │ ─────────────────────▶ │   FastAPI Backend    │
│  (Arabic RTL Chat)  │ ◀───────────────────── │  (/health, /query)   │
└─────────────────────┘   {answer, sources}    └──────────┬───────────┘
                                                          │
                          ┌───────────────────────────────┴───────────────┐
                          ▼                                               ▼
           ┌──────────────────────────────┐              ┌──────────────────────────────┐
           │   ChromaDB Vector Store      │              │      Ollama Local LLM        │
           │ (intfloat/multilingual-e5-   │              │        (qwen2.5:3b)          │
           │            small)            │              │    Strict Grounded Prompt    │
           └──────────────────────────────┘              └──────────────────────────────┘
```

**Flow:** the question is embedded → top-K chunks are retrieved from ChromaDB → the chunks are passed to the local LLM with a strict "answer only from context" prompt → the answer is returned together with chapter + page sources.

---

## 3. Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python, FastAPI, Uvicorn, Pydantic |
| Vector store & embeddings | ChromaDB, SentenceTransformers (`intfloat/multilingual-e5-small`) |
| LLM engine | Ollama (`qwen2.5:3b`) |
| Frontend | Streamlit (custom Arabic RTL CSS) |
| Testing & containerization | Pytest, Docker |
| Prototyping & evaluation | Jupyter Notebook (`notebooks/rag_pipeline.ipynb`) |

---

## 4. Project Structure

```text
Rag_assistant_project/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── routes/
│   │   │       └── query.py         # POST /query endpoint definition
│   │   ├── core/
│   │   │   └── config.py            # Environment & model configuration
│   │   ├── schemas/
│   │   │   └── query.py             # Request & response Pydantic models
│   │   ├── services/
│   │   │   ├── retrieval.py         # ChromaDB semantic search service
│   │   │   └── generation.py        # Ollama grounded generation service
│   │   ├── utils/
│   │   │   └── logging_config.py    # Structured application logging
│   │   └── main.py                  # FastAPI application entrypoint
│   ├── data/
│   │   └── vector_store/            # Persisted ChromaDB collection (< 30 MB)
│   ├── tests/
│   │   └── test_query.py            # Automated API unit & integration tests
│   ├── .env.example
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── .streamlit/
│   │   └── config.toml              # Streamlit theme & server configuration
│   ├── app.py                       # Streamlit Arabic RTL chat interface
│   ├── api_client.py                # HTTP client with timeout & error handling
│   ├── .env.example
│   └── requirements.txt
├── data/
│   ├── raw/                         # Original PDF (git-ignored, see Section 5)
│   └── processed/
│       ├── french_campaign_clean.parquet
│       ├── french_campaign_chunks.parquet
│       ├── french_campaign_sources.parquet
│       └── rag_evaluation_10q.csv
├── notebooks/
│   └── rag_pipeline.ipynb           # Ingestion, chunking & Phase 2.6 evaluation
├── docs/
│   └── screenshots/
│       ├── in_domain_query.png
│       ├── in_domain_query_2.png
│       └── out_of_domain.png
├── .gitignore
└── README.md
```

---

## 5. Domain & Data Description

- **Domain:** Modern Egyptian & French history (1798–1801 AD).
- **Corpus:** Cleaned and chunked Arabic text of the book, stored in `data/processed/french_campaign_chunks.parquet` with metadata (`chunk_id`, `chapter`, `page`).
- **Vector store:** A pre-indexed ChromaDB collection is committed in `backend/data/vector_store/` (under 30 MB), so the app runs immediately after cloning. **You do not need the PDF to run the app.**

### Obtaining the raw document (only needed to rebuild the index)

The original PDF is large and is therefore **excluded from the repository** (see `.gitignore`).

1. The book is published for free by **Hindawi Foundation** — search for the title *"الحملة الفرنسية وخروج الفرنسيين من مصر"* on [hindawi.org](https://www.hindawi.org) and download the PDF.
2. Save it as `data/raw/french_campaign.pdf`.
3. Open `notebooks/rag_pipeline.ipynb` and run the ingestion cells (PDF extraction → Arabic cleaning → chunking → embedding → ChromaDB). The cleaning step fixes Arabic ligature extraction issues (e.g. `الفرنسيني` → `الفرنسيين`), removes running headers and page numbers, and keeps page/chapter metadata.

---

## 6. Setup & Running Instructions

### Prerequisites

- Python 3.10+
- [Ollama](https://ollama.com/download) installed and running

Pull the local language model:

```bash
ollama pull qwen2.5:3b
```

### Backend Setup

```bash
git clone https://github.com/Ahmd00z/Rag_assistant_project.git
cd Rag_assistant_project

python -m venv .venv
```

Activate the virtual environment:

```powershell
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
```

```bash
# Linux / macOS
source .venv/bin/activate
```

Install dependencies and create the env file:

```bash
cd backend
pip install -r requirements.txt
```

```powershell
# Windows
copy .env.example .env
```

```bash
# Linux / macOS
cp .env.example .env
```

Configure `backend/.env` using the table in Section 7 (the defaults work out of the box), then start the FastAPI server from inside `backend/`:

```bash
uvicorn app.main:app
```

The API is now available at `http://localhost:8000` (interactive docs at `http://localhost:8000/docs`).

### Frontend Setup

Open a **second terminal** in the repository root:

```bash
cd frontend
```

Activate the same virtual environment (`..\.venv\Scripts\Activate.ps1` on Windows, `source ../.venv/bin/activate` on Linux/macOS), then:

```bash
pip install -r requirements.txt
```

```powershell
# Windows
copy .env.example .env
```

```bash
# Linux / macOS
cp .env.example .env
```

```bash
streamlit run app.py
```

Open <http://localhost:8501> in your browser.

### Run Tests

```bash
cd backend
pytest
```

### (Optional) Docker — backend only

```bash
cd backend
docker build -t rag-backend .
docker run -p 8000:8000 --env-file .env rag-backend
```

> Ollama runs on the host machine, so set `OLLAMA_HOST` to an address the container can reach (for example `http://host.docker.internal:11434`).

---

## 7. Environment Variables

| Location | Variable | Description | Example / Default |
|---|---|---|---|
| `backend/.env` | `VECTOR_STORE_DIR` | Path to the persisted ChromaDB directory | `./data/vector_store` |
| `backend/.env` | `COLLECTION_NAME` | Name of the ChromaDB collection | `french_campaign` |
| `backend/.env` | `EMBED_MODEL_NAME` | HuggingFace embedding model identifier | `intfloat/multilingual-e5-small` |
| `backend/.env` | `LLM_MODEL_NAME` | Local Ollama model tag | `qwen2.5:3b` |
| `backend/.env` | `OLLAMA_HOST` | Local Ollama API endpoint | `http://localhost:11434` |
| `backend/.env` | `TOP_K` | Number of retrieved passages per query | `3` |
| `backend/.env` | `FRONTEND_ORIGINS` | Allowed CORS origins for the frontend | `http://localhost:8501,http://localhost:7860` |
| `backend/.env` | `LOG_LEVEL` | Backend logging verbosity | `INFO` |
| `frontend/.env` | `API_BASE_URL` | FastAPI backend base URL | `http://localhost:8000` |

---

## 8. API Reference

### `GET /health`

Verifies that the backend is up and the vector store is ready.

```bash
curl http://localhost:8000/health
```

### `POST /query`

Answers an Arabic historical question strictly from the retrieved book chunks.

**Request body**

| Field | Type | Description |
|---|---|---|
| `question` | string | The user's question in Arabic |

**curl example**

```bash
curl -X POST "http://localhost:8000/query" \
  -H "Content-Type: application/json" \
  -d "{\"question\": \"ما أهم الصحف التي أنشأها الفرنسيون في مصر؟\"}"
```

**Response (200 OK)**

```json
{
  "answer": "اختصت الصحف التي أنشأها الفرنسيون بنشر بحوث العلماء، وكانت صحيفة لاديكاد إجبسيين هي الصحيفة التي اختصت بنشر تلك البحوث.\n\nالمصدر: فصل \"أثر التجربة الاستعمارية\" (صـ 667)",
  "sources": [
    "fc_01922 (أثر التجربة الاستعمارية، صـ 667)"
  ]
}
```

---

## 9. Evaluation Results (Phase 2.6)

Evaluated on 10 diverse historical benchmark queries (`data/processed/rag_evaluation_10q.csv`) covering invasion motives, the Alexandria landing, General Menou's biography and colonial policy, administrative reforms, the Battle of the Nile (Aboukir), the Convention of El-Arish, the final French surrender, and the post-expedition impact.

| Metric | Result |
|---|---|
| Retrieval Hit Rate @3 | **10 / 10 (100%)** |
| Average Top-1 Cosine Similarity | **0.9245** (range 0.8997 – 0.9459) |
| Out-of-Domain Refusal | **100%** — questions outside the book are refused without hallucination |

| # | Question | Primary Source | Similarity | Correct? |
|---|---|---|---|---|
| 1 | ما هي دوافع فرنسا لغزو مصر واحتلالها؟ | فصل "غزو مصر" (صـ 151) | 0.8997 | ✅ Yes |
| 2 | متى وصلت الحملة الفرنسية إلى الإسكندرية وكيف واجهها أهلها؟ | فصل "غزو مصر" (صـ 92-93) | 0.9115 | ✅ Yes |
| 3 | من هو الجنرال جاك منو وكيف تدرج في مناصبه العسكرية؟ | فصل "سيرة منو" (صـ 15) | 0.9228 | ✅ Yes |
| 4 | ما هو موقف الجنرال منو من البقاء في مصر واستعمارها؟ | فصل "التجربة الاستعمارية" (صـ 238) | 0.9459 | ✅ Yes |
| 5 | كيف تعاملت إدارة الحملة الفرنسية مع المصريين والعلماء؟ | فصل "غزو مصر" (صـ 100) | 0.9214 | ✅ Yes |
| 6 | ما هي أبرز الإصلاحات الإدارية والاقتصادية أثناء التجربة الاستعمارية؟ | فصل "التجربة الاستعمارية" (صـ 263) | 0.9244 | ✅ Yes |
| 7 | ما دور معركة أبي قير البحرية في حصار الحملة الفرنسية؟ | فصل "غزو مصر" (صـ 98) | 0.9342 | ✅ Yes |
| 8 | كيف جرت مفاوضات خروج الفرنسيين من مصر ومعاهدة العريش؟ | فصل "غزو مصر" (صـ 171-172) | 0.9337 | ✅ Yes |
| 9 | ما هي الظروف التي أدت إلى استسلام القوات الفرنسية النهائي وخروجها؟ | فصل "خروج الفرنسيين" (صـ 502-503) | 0.9432 | ✅ Yes |
| 10 | ما هي أبرز آثار التجربة الاستعمارية الفرنسية على مصر بعد رحيل الحملة؟ | فصل "أثر التجربة الاستعمارية" (صـ 559) | 0.9086 | ✅ Yes |

---

## 10. Screenshots

### Main interface — in-domain query with source citation

The sidebar lists the book's chapters with their starting pages; each answer shows the chapter and page it was drawn from, plus an expandable list of the 3 retrieved passages.

<img width="1917" height="872" alt="Screenshot 2026-11-27 022901" src="https://github.com/user-attachments/assets/de714dca-a672-4f0a-ae44-58c31065cc38" />


### Out-of-domain refusal (hallucination prevention)

A question unrelated to the book gets an explicit "no answer found in the book" response instead of an invented one.

<img width="1917" height="447" alt="Screenshot 2026-11-27 022937" src="https://github.com/user-attachments/assets/b0e82b40-028b-46e0-a545-90e12016ca18" />


### Another in-domain query

<img width="1917" height="865" alt="Screenshot 2026-11-27 023009" src="https://github.com/user-attachments/assets/5793d9e6-9dc4-4c0b-9a2e-119702133648" />


---

## 11. Notes & Limitations

- Everything runs locally: no data leaves your machine and no external API key is needed.
- Answer quality depends on the small local model (`qwen2.5:3b`); a larger Ollama model can be set via `LLM_MODEL_NAME`.
- The assistant answers only from the book. Facts the book does not cover will (by design) be refused.
