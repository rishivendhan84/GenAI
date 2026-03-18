# HC Chatbot GenAI — Project Companion

> Your working guide to the Hair & Compounds AI Chatbot codebase.
> Keep this open while you work.

---

## What This Project Is

A production-ready AI customer support chatbot for **haircompounds.com** (Shopify store). It handles product recommendations, order lookups, returns, wholesale inquiries, and general FAQ — all via an embedded React widget or Streamlit demo.

**Core pattern:** User message → intent classification → specialized chain → streamed response

---

## Tech Stack at a Glance

| Layer | Technology |
|---|---|
| Backend | Python 3.11, FastAPI, LangChain |
| LLM (primary) | Google Gemini 2.0 Flash |
| LLM (fallback) | Claude Haiku 4.5 |
| Embeddings (dev) | HuggingFace `all-MiniLM-L6-v2` |
| Embeddings (prod) | OpenAI `text-embedding-3-small` |
| Vector DB (dev) | ChromaDB (local `./chroma_db/`) |
| Vector DB (prod) | PostgreSQL + pgvector |
| Session/Cache | Redis |
| Frontend | React 18 + Vite (IIFE widget) |
| Demo UI | Streamlit |
| Infra | Docker + Docker Compose |
| CI/CD | GitHub Actions |
| Observability | LangSmith + Sentry + structured JSON logs |

---

## Project Structure

```
HC_chatbot_GenAI/
│
├── src/                          # Backend application
│   ├── main.py                   # FastAPI entry point (CORS, lifespan, routes)
│   ├── config.py                 # All settings via Pydantic + .env
│   │
│   ├── api/
│   │   ├── chat.py               # POST /api/chat and /api/chat/stream (SSE)
│   │   ├── admin.py              # Admin: ingest, cache clear, status
│   │   └── webhook.py            # Shopify webhook handlers (HMAC-verified)
│   │
│   ├── chains/
│   │   ├── router_chain.py       # Intent classifier + route dispatcher
│   │   ├── rag_chain.py          # Corrective RAG (CRAG) implementation
│   │   ├── product_chain.py      # Product recommendations (RAG + Shopify)
│   │   └── order_chain.py        # Order status (Admin API + email verify)
│   │
│   ├── prompts/
│   │   ├── system_prompt.py      # Master H&C system prompt (RTCFR framework)
│   │   ├── support_prompts.py    # Intent-specific prompts (returns, pro, custom, FAQ)
│   │   └── product_prompts.py    # Product matching + color matching flows
│   │
│   ├── vectorstore/
│   │   ├── store.py              # ChromaDB/PGVector init (lazy)
│   │   ├── ingest.py             # Scrape → chunk → embed → store pipeline
│   │   └── embeddings.py        # HuggingFace (dev) or OpenAI (prod) embeddings
│   │
│   ├── shopify/
│   │   ├── storefront.py         # Storefront GraphQL API (products, collections)
│   │   ├── admin_api.py          # Admin GraphQL API (orders, inventory)
│   │   └── cache.py              # Redis caching wrapper for Shopify responses
│   │
│   ├── memory/
│   │   └── session.py            # Redis-backed conversation history (40 msg / 30 min TTL)
│   │
│   └── utils/
│       ├── sanitize.py           # Prompt injection defense + input length limits
│       ├── tokens.py             # tiktoken token counting
│       └── logger.py             # JSON logs (prod) / pretty logs (dev)
│
├── widget/                       # React frontend widget
│   ├── src/
│   │   ├── main.jsx              # Widget mount point
│   │   ├── components/
│   │   │   ├── ChatWidget.jsx    # Main chat UI (open/close, messages, input)
│   │   │   ├── MessageBubble.jsx # Individual message with streaming indicator
│   │   │   ├── QuickReplies.jsx  # Quick action buttons
│   │   │   └── ProductCard.jsx   # Product display card
│   │   ├── hooks/
│   │   │   └── useChat.js        # Chat state + SSE streaming hook
│   │   └── styles/index.css      # Tailwind styles
│   └── vite.config.js            # Builds to IIFE (single JS file for Shopify)
│
├── streamlit_app/
│   └── app.py                    # Stakeholder demo with debug panel
│
├── tests/
│   ├── conftest.py               # Pytest fixtures
│   ├── test_chains.py            # Chain unit tests
│   ├── test_retrieval.py         # RAG retrieval tests
│   └── test_shopify.py           # Shopify API mock tests
│
├── notebooks/                    # Jupyter experiments (not production code)
│   ├── 01_prompt_testing.ipynb
│   ├── 02_rag_pipeline.ipynb
│   ├── 03_shopify_api_tests.ipynb
│   └── 04_eval_dataset.ipynb
│
├── data/
│   └── faq.csv                   # 11 FAQ entries for knowledge base
│
├── chroma_db/                    # Local vector DB (dev only, not committed)
├── Dockerfile                    # Multi-stage Python build
├── docker-compose.yml            # API + Redis + PostgreSQL stack
├── requirements.txt              # Python dependencies
├── .env.example                  # Template for secrets
├── .env                          # Actual secrets (never commit)
└── HC_Chatbot_Execution_Plan.md  # Full business/architecture doc (62KB)
```

---

## How to Run

### Option 1: Streamlit Demo (quickest)
```bash
# Install deps
pip install -r requirements.txt

# Copy and fill in env
cp .env.example .env

# Run demo
streamlit run streamlit_app/app.py
```

### Option 2: Full Docker Stack
```bash
docker-compose up -d

# Check health
curl http://localhost:8000/health

# Logs
docker-compose logs -f api
```

### Option 3: Local FastAPI (dev)
```bash
pip install -r requirements.txt
cp .env.example .env       # fill in your keys

uvicorn src.main:app --reload --port 8000
```

### Ingest the Knowledge Base (required first time)
```bash
# Scrapes 17 H&C URLs + loads faq.csv → embeds → stores in ChromaDB
python -m src.vectorstore.ingest

# Or via API endpoint (dev/staging only)
curl -X POST http://localhost:8000/api/admin/ingest
```

### Build the React Widget
```bash
cd widget
npm install
npm run build
# Output: widget/dist/hc-chat-widget.js  ← embed this in Shopify
```

### Run Tests
```bash
pytest tests/ -v
```

---

## Environment Variables (.env)

```bash
# LLM APIs
GOOGLE_API_KEY=AI...                          # Required — primary LLM
OPENAI_API_KEY=sk-...                         # Required in prod (embeddings)
ANTHROPIC_API_KEY=sk-ant-...                  # Fallback LLM

# Shopify
SHOPIFY_STORE=hair-compounds                  # Store subdomain
STOREFRONT_ACCESS_TOKEN=...                   # Public token (read-only)
ADMIN_API_KEY=shpat_...                       # Private token (orders)

# Storage
DATABASE_URL=postgresql://user:pass@localhost:5432/hc_chatbot
REDIS_URL=redis://localhost:6379

# Observability
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=ls__...
SENTRY_DSN=https://...@sentry.io/...

# App
ENVIRONMENT=development                       # development | production
LOG_LEVEL=INFO
CHAT_SESSION_TTL=1800                         # 30 min session expiry

# Models (optional overrides)
PRIMARY_MODEL=gemini-2.0-flash
FALLBACK_MODEL=claude-haiku-4-5-20251001
EMBEDDING_MODEL_DEV=all-MiniLM-L6-v2
EMBEDDING_MODEL_PROD=text-embedding-3-small

# Limits
RATE_LIMIT_PER_MINUTE=20
MAX_INPUT_TOKENS=1000
```

---

## Request Flow (End-to-End)

```
User types message in widget
         |
POST /api/chat/stream  { message, session_id }
         |
[src/utils/sanitize.py]  Prompt injection check + token limit
         |
[src/memory/session.py]  Load conversation history from Redis
         |
[src/chains/router_chain.py]  Classify intent (Gemini call)
         |
         +------ greeting_chitchat  ──→  direct Gemini response
         |
         +------ product_recommendation
         |       product_details        ──→  [product_chain.py]
         |       color_matching              RAG + Shopify Storefront API (parallel)
         |
         +------ order_status  ──→  [order_chain.py]
         |                          extract order# + email → Shopify Admin API
         |
         +------ returns_exchanges
         |       pro_access            ──→  [rag_chain.py]
         |       custom_orders              CRAG: retrieve → evaluate → correct → generate
         |       general_faq
         |
         +------ escalate  ──→  static handoff message
         |
Stream tokens via SSE  →  MessageBubble.jsx renders in real time
         |
[src/memory/session.py]  Save turn to Redis
```

---

## The 10 Intents

| Intent | Handler | What It Does |
|---|---|---|
| `greeting_chitchat` | router_chain inline | Friendly reply, no retrieval |
| `product_recommendation` | product_chain.py | Find My Match + Shopify search |
| `product_details` | product_chain.py | Specs, pricing, availability |
| `color_matching` | product_chain.py | Color chart guidance |
| `order_status` | order_chain.py | Look up order (email required) |
| `returns_exchanges` | rag_chain.py | Return policy and process |
| `pro_access` | rag_chain.py | Wholesale/licensing info |
| `custom_orders` | rag_chain.py | Grey blends, private label, bridal |
| `general_faq` | rag_chain.py | Knowledge base Q&A |
| `escalate` | static response | Human handoff |

---

## Corrective RAG (CRAG) Logic

The core retrieval strategy in `src/chains/rag_chain.py`:

```
retrieve_documents(question, metadata_filter={}, k=5)
         |
evaluate_retrieval(question, docs)
         |
         +-- "correct"    → use docs as-is → generate answer
         |
         +-- "ambiguous"  → re-rank / extract best parts → generate answer
         |
         +-- "incorrect"  → broaden search (k=8, no metadata filter)
                           → if still poor → return generic fallback message
```

**Metadata filters** (used by product/support chains to narrow retrieval):
- `type`: `faq`, `policy`, `guide`, `blog`, `custom_order`, `reference`, `general`
- `category`: `faq`, `returns`, `shipping`, `weft`, `poly_bond`, etc.

---

## Shopify Integration

### Storefront API (`src/shopify/storefront.py`)
- Public GraphQL — no auth risk
- `search_products(query)` → formatted product cards (5-min Redis cache)
- `get_product_by_handle(handle)` → full details
- `get_collections()` → browse collections

### Admin API (`src/shopify/admin_api.py`)
- Private token — server-side only
- `lookup_order(order_number, email)` → **email verification required**
- `check_inventory(product_id)` → live stock levels (30-sec cache)

### Webhooks (`src/api/webhook.py`)
- HMAC signature verified on every request
- `POST /api/webhooks/products/update` → clears product caches
- `POST /api/webhooks/orders/updated` → clears order cache

---

## Redis Keys & TTLs

| Key Pattern | TTL | Content |
|---|---|---|
| `chat:{session_id}` | 1800s (30 min) | JSON array of messages (max 40) |
| `products:{query_hash}` | 300s (5 min) | Shopify product search results |
| `order:{order_number}` | 60s (1 min) | Order status response |
| `inventory:{product_id}` | 30s | Inventory levels |

---

## API Endpoints Reference

```
GET  /health                        Health check
GET  /                              Root info

POST /api/chat                      Non-streaming chat
POST /api/chat/stream               Streaming SSE chat  ← main endpoint

POST /api/admin/ingest              Re-ingest knowledge base (dev only)
POST /api/admin/cache/clear         Flush Redis caches (dev only)
GET  /api/admin/status              System status

POST /api/webhooks/products/update
POST /api/webhooks/products/create
POST /api/webhooks/orders/updated
```

**Chat request body:**
```json
{
  "message": "What's your return policy?",
  "session_id": "uuid-string"
}
```

**SSE stream format:**
```
data: {"token": "Our", "done": false}
data: {"token": " return", "done": false}
data: {"token": "", "done": true}
```

---

## Security Model

| Threat | Mitigation |
|---|---|
| Prompt injection | `sanitize.py` regex patterns + length limit (1000 tokens) |
| Order data exposure | Email verification required before returning any order info |
| Admin endpoint abuse | Admin routes return 403 in `ENVIRONMENT=production` |
| Webhook spoofing | HMAC-SHA256 signature verification on all Shopify webhooks |
| API abuse | Rate limiting: 20 req/min per IP |
| CORS | Restricted to `haircompounds.com` and `*.myshopify.com` only |

---

## Knowledge Base Sources

17 H&C website URLs are scraped + `data/faq.csv` (11 entries). Topics covered:
- Product guides (weft extensions, poly bond, tape-in)
- Return/exchange policy
- Shipping policy
- Pro/wholesale access
- Custom order process
- Color matching guide
- Blog posts (care tips, tutorials)

**To add new sources:** edit `src/vectorstore/ingest.py` → `KNOWLEDGE_SOURCES` list, then re-run ingest.

---

## Key Files to Read First

When starting on a task, these are the highest-value files to read:

| Task Area | Read These First |
|---|---|
| Understanding the app | `src/main.py`, `src/config.py` |
| Changing chat behavior | `src/chains/router_chain.py`, `src/prompts/system_prompt.py` |
| Fixing RAG / retrieval | `src/chains/rag_chain.py`, `src/vectorstore/store.py` |
| Product features | `src/chains/product_chain.py`, `src/shopify/storefront.py` |
| Order features | `src/chains/order_chain.py`, `src/shopify/admin_api.py` |
| Adding new intents | `src/chains/router_chain.py`, `src/prompts/support_prompts.py` |
| Frontend / widget | `widget/src/hooks/useChat.js`, `widget/src/components/ChatWidget.jsx` |
| Knowledge base | `src/vectorstore/ingest.py`, `data/faq.csv` |
| Infrastructure | `docker-compose.yml`, `Dockerfile` |
| Full business context | `HC_Chatbot_Execution_Plan.md` |

---

## Common Tasks

### Add a new intent
1. Add intent name to `router_chain.py` → `INTENT_SCHEMA` and routing logic
2. Add prompt template in `src/prompts/support_prompts.py`
3. Either create a new chain file or handle inline in router

### Update system behavior / tone
Edit `src/prompts/system_prompt.py` — the RTCFR framework prompt

### Add knowledge base content
- For web pages: add URL to `KNOWLEDGE_SOURCES` in `src/vectorstore/ingest.py`
- For Q&A pairs: add rows to `data/faq.csv`
- Then re-run: `python -m src.vectorstore.ingest`

### Change LLM model
Edit `src/config.py` → `PRIMARY_MODEL` or `FALLBACK_MODEL`, or override in `.env`

### Debug a chat response
1. Enable LangSmith tracing: `LANGCHAIN_TRACING_V2=true` in `.env`
2. Check LangSmith dashboard for full trace
3. Or run Streamlit demo which has a built-in debug panel

### Clear stuck cache
```bash
curl -X POST http://localhost:8000/api/admin/cache/clear
# or directly:
redis-cli FLUSHDB
```

---

## Deployment (Production)

```bash
# Build and push Docker image
docker build -t hc-chatbot:latest .

# Set ENVIRONMENT=production in .env
# Switch to PGVector (DATABASE_URL set to postgres)
# Switch to OpenAI embeddings (OPENAI_API_KEY required)

# Run stack
docker-compose -f docker-compose.yml up -d

# Ingest knowledge base in prod
curl -X POST https://your-domain.com/api/admin/ingest \
  -H "X-Admin-Key: your-secret"
```

**Widget deployment to Shopify:**
```bash
cd widget && npm run build
# Upload widget/dist/hc-chat-widget.js to Shopify CDN
# Add to theme.liquid:
# <script src="{{ 'hc-chat-widget.js' | asset_url }}" defer></script>
```

---

## Differences: Dev vs Prod

| Setting | Development | Production |
|---|---|---|
| Vector DB | ChromaDB (local) | PostgreSQL + pgvector |
| Embeddings | HuggingFace (free) | OpenAI (paid, better) |
| Logging | Pretty console | JSON structured |
| Admin endpoints | Enabled | Disabled (403) |
| CORS | Permissive | Restricted to HC domains |
| LangSmith | Optional | Enabled |
| Sentry | Optional | Enabled |

---

## Dependencies Quick Reference

```
fastapi, uvicorn           — web server
langchain + langchain-*    — LLM orchestration
langchain-google-genai     — Gemini integration
langchain-openai           — OpenAI embeddings
chromadb                   — dev vector store
pgvector                   — prod vector store
sentence-transformers      — HuggingFace embeddings
redis[hiredis]             — session + cache
httpx                      — async HTTP (Shopify API calls)
beautifulsoup4             — web scraping for ingest
tiktoken                   — token counting
rank_bm25                  — fallback BM25 retrieval
pydantic-settings          — config management
langsmith                  — LLM tracing
sentry-sdk[fastapi]        — error tracking
streamlit                  — demo UI
pytest + pytest-asyncio    — testing
ruff                       — linting
```

---

## Known Limitations

- No scheduled auto-scraping — knowledge base must be manually re-ingested when site changes
- English only — no i18n support
- No user authentication — sessions are anonymous (session_id only)
- Custom order portal is a redirect, not embedded
- Inventory sync has 30s delay (cache-based, not real-time push)

---

*Last analysed: 2026-03-18*
