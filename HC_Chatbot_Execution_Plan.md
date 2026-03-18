# Hair & Compounds — AI Chatbot Execution Plan

### From Zero to Production: Complete GenAI Architect Blueprint
> **Project:** AI-Powered Chatbot for haircompounds.com (Shopify)
> **Author:** Rishi Vendhan | **Stack:** Python-First (No Node.js)
> **Date:** March 2026

---

## 1. PROJECT DEFINITION

### 1.1 What We're Building

An AI chatbot embedded into the Hair & Compounds Shopify storefront (haircompounds.com) that provides real-time, context-aware customer assistance. The chatbot reads from H&C's knowledge base (44 FAQs, blogs, product guides, policies), connects to Shopify APIs for live product/order data, and uses Retrieval-Augmented Generation to give accurate, grounded answers.

### 1.2 Business Goals

- Reduce support ticket volume by 30–50% within 3 months
- Provide 24/7 intelligent self-service (currently Mon–Fri 8 AM–5 PM PST only)
- Guide customers through Pro-Access signup, product selection, and checkout
- Reduce cart abandonment through proactive checkout assistance
- Keep operational cost under $35/month at 1,000 sessions

### 1.3 Who Uses It

**B2B — Licensed Stylists & Salons (primary):** Pro-Access setup, wholesale pricing, bulk ordering, texture/color matching for clients, reorder guidance, custom order portal navigation.

**B2C — Individual Customers:** Product selection, color matching, shipping/returns questions, care instructions, checkout help.

### 1.4 Core Feature Set (8 Capabilities)

| # | Feature | What It Does | Data Source |
|---|---------|-------------|-------------|
| 1 | **Find My Match** | 3-step guided questionnaire: texture → color → method → filtered product recommendations | Shopify Storefront API + RAG (guides) |
| 2 | **Pro-Access Help** | Guides through license verification, links to application form, explains wholesale tiers, 1-day approval | RAG (FAQ + policy) |
| 3 | **Order & Shipping** | Real-time order status, tracking numbers, same-day cutoff (1 PM PST) reminders, shipping method info | Shopify Admin API |
| 4 | **Returns & Exchanges** | 30-day return policy explanation, eligibility checking (unused/unaltered), return form link, exceptions (custom orders non-refundable, sale items final) | RAG (policy) + Admin API |
| 5 | **Custom Orders** | Grey blends, private label, wigmaker, bridal — guides to portal.haircompounds.com | RAG (custom order pages) |
| 6 | **Checkout Assistance** | Payment options, shipping selection, abandoned cart re-engagement | Storefront API (Cart) |
| 7 | **Color/Texture Matching** | Expert guidance referencing H&C's 44+ color options, texture guide, links to Typeform Color Match Service | RAG (color chart, texture guide) + product images |
| 8 | **Product Details** | Real-time specs, pricing, availability for Hand-Tied Wefts, Poly Bond, Cylinder I-Tip | Storefront API + RAG (product guides) |

### 1.5 Scope Boundaries

**In Scope (Phase 1):** All 8 features above, Shopify API integration, web chat widget, conversation memory, streaming responses.

**Out of Scope (Phase 1):** Payment processing, account creation on behalf of users, direct cart manipulation, AR/virtual try-on, voice interface, WhatsApp/Instagram (future phase), CRM integration.

---

## 2. TECH STACK (FINAL DECISIONS)

### 2.1 Stack Overview

```
FRONTEND              BACKEND                AI / NLP                DATA
──────────            ──────────             ──────────              ──────────
React.js              FastAPI (Python)       LangChain + LCEL        PostgreSQL + pgvector
Tailwind CSS          Pydantic               Gemini 2.5 Flash        Shopify Storefront API
Shopify ScriptTag     Uvicorn / Gunicorn     OpenAI Embeddings       Shopify Admin API
                      Redis (sessions)       LangSmith (tracing)     Redis (cache)
                      python-dotenv                                  ChromaDB (dev only)

INFRA                 MONITORING             SECURITY
──────────            ──────────             ──────────
Railway (or Render)   LangSmith              Input sanitization
GitHub Actions        Sentry                 Prompt injection defense
Docker                PostHog (analytics)    Rate limiting (Redis)
Cloudflare            Structured logging     Admin API server-only
```

### 2.2 Why Each Choice

| Layer | Decision | Rationale |
|-------|----------|-----------|
| **Backend** | **FastAPI** (not Flask) | Async-native — critical for concurrent LLM + Shopify API calls. Auto-generates Swagger docs. Pydantic validation is built-in and LangChain uses Pydantic everywhere. SSE streaming support for token-by-token responses. |
| **Orchestration** | **LangChain + LCEL** | The pipe operator (`prompt \| llm \| parser`) makes chains composable. Provider-agnostic — swap LLMs via config. Supports streaming, parallel execution, memory, and all RAG variants we need. |
| **Primary LLM** | **Gemini 2.5 Flash** via `langchain-google-genai` | ~$0.01–0.02 per session. Cost-efficient for high volume. Wrapped in LangChain so swapping models is a config change. |
| **Fallback LLM** | **Claude Haiku 4.5** or **GPT-4o-mini** | Auto-triggered if Gemini is down or for quality-critical flows (returns, order disputes). LangChain's `with_fallbacks()` makes this trivial. |
| **Embeddings (dev)** | **`all-MiniLM-L6-v2`** via sentence-transformers | Free, local, 384 dims. Zero API cost during development. |
| **Embeddings (prod)** | **OpenAI `text-embedding-3-small`** | 1536 dims, $0.02/1M tokens. H&C's entire knowledge base embeds for < $0.01 total. |
| **Vector Store (dev)** | **ChromaDB** | Zero config, embedded, persists to disk. Perfect for Jupyter / Streamlit prototyping. |
| **Vector Store (prod)** | **PostgreSQL + pgvector** | Runs on Railway/Supabase/Neon (free tier). No separate service. SQL-native metadata filtering. |
| **Session / Cache** | **Redis** | Conversation history (TTL auto-expiry at 30 min), Shopify response caching (5-min products, 1-min orders), rate limiting. |
| **Tracing** | **LangSmith** | Free tier = 5K traces/month. Every chain execution traced: retrieval results, LLM call, latency, token cost. Critical for debugging. |
| **Hosting** | **Railway** | Python-native, Redis add-on, PostgreSQL add-on, GitHub auto-deploy. $5–20/month. |

### 2.3 Python Project Structure

```
hc-chatbot/
├── .env                          # API keys (NEVER commit)
├── .gitignore
├── requirements.txt
├── Dockerfile
├── docker-compose.yml            # FastAPI + Redis + PostgreSQL (local dev)
│
├── src/
│   ├── __init__.py
│   ├── main.py                   # FastAPI app entry point
│   ├── config.py                 # Pydantic BaseSettings (reads .env)
│   │
│   ├── api/
│   │   ├── __init__.py
│   │   ├── chat.py               # POST /api/chat + POST /api/chat/stream (SSE)
│   │   ├── webhook.py            # Shopify webhook handlers (product/content updates)
│   │   └── admin.py              # Knowledge base management (re-ingest, status)
│   │
│   ├── chains/
│   │   ├── __init__.py
│   │   ├── router_chain.py       # Intent classification → route to correct chain
│   │   ├── rag_chain.py          # Main RAG chain with Corrective RAG logic
│   │   ├── product_chain.py      # Find My Match + product recommendations
│   │   └── order_chain.py        # Order lookup + tracking + returns guidance
│   │
│   ├── prompts/
│   │   ├── __init__.py
│   │   ├── system_prompt.py      # Master H&C system prompt (RTCFR framework)
│   │   ├── product_prompts.py    # Find My Match, color matching prompts
│   │   ├── support_prompts.py    # FAQ, returns, shipping prompts
│   │   └── safety_prompts.py     # Injection defense, guardrails
│   │
│   ├── vectorstore/
│   │   ├── __init__.py
│   │   ├── embeddings.py         # Embedding model setup (dev vs prod)
│   │   ├── store.py              # ChromaDB (dev) / pgvector (prod)
│   │   └── ingest.py             # Content ingestion pipeline (scrape → chunk → embed → store)
│   │
│   ├── shopify/
│   │   ├── __init__.py
│   │   ├── storefront.py         # Storefront API — products, collections, cart (GraphQL)
│   │   ├── admin_api.py          # Admin API — orders, customers, inventory (GraphQL)
│   │   └── cache.py              # Redis caching wrapper for Shopify responses
│   │
│   ├── memory/
│   │   ├── __init__.py
│   │   └── session.py            # Redis-backed conversation history (per session_id)
│   │
│   └── utils/
│       ├── __init__.py
│       ├── sanitize.py           # Prompt injection defense (input cleaning)
│       ├── tokens.py             # Token counting via tiktoken
│       └── logger.py             # Structured logging
│
├── data/                         # Knowledge base source content
│   ├── faq.csv                   # 44 Q&A pairs
│   ├── policies/                 # Return policy, shipping policy, Pro-Access terms
│   ├── guides/                   # Hand-Tied Weft, Poly Bond, I-Tip, Curly, Color, Texture
│   └── blogs/                    # Education blog markdown exports
│
├── notebooks/                    # Jupyter experiments (Phase 0)
│   ├── 01_prompt_testing.ipynb
│   ├── 02_rag_pipeline.ipynb
│   ├── 03_shopify_api_tests.ipynb
│   └── 04_eval_dataset.ipynb
│
├── streamlit_app/                # Stakeholder demo prototype (Phase 1)
│   └── app.py
│
└── tests/
    ├── test_chains.py
    ├── test_retrieval.py
    └── test_shopify.py
```

### 2.4 Dependencies (requirements.txt)

```
# Core Framework
fastapi==0.115.0
uvicorn[standard]==0.30.0
pydantic==2.9.0
pydantic-settings==2.5.0
python-dotenv==1.0.1

# LangChain Ecosystem
langchain>=0.3.0
langchain-core>=0.3.0
langchain-community>=0.3.0
langchain-google-genai>=2.0.0
langchain-openai>=0.2.0

# Vector Stores
chromadb>=0.5.0             # Development
pgvector>=0.3.0             # Production

# Embeddings
sentence-transformers>=3.0  # Development (free local embeddings)
openai>=1.50.0              # Production embeddings + optional fallback LLM

# HTTP & Async
httpx>=0.27.0
redis[hiredis]>=5.1.0

# Utilities
tiktoken>=0.7.0
rank_bm25>=0.2.2            # Hybrid search (BM25 + semantic)

# Monitoring
langsmith>=0.1.0
sentry-sdk[fastapi]>=2.14.0

# Development
streamlit>=1.38.0
jupyter>=1.1.0
```

### 2.5 Environment Variables (.env)

```bash
# LLM APIs
GOOGLE_API_KEY=AI...
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...         # Optional fallback LLM

# Shopify
SHOPIFY_STORE=hair-compounds
STOREFRONT_ACCESS_TOKEN=...          # Public — safe for frontend
ADMIN_API_KEY=shpat_...              # Private — NEVER expose to client

# Database
DATABASE_URL=postgresql://user:pass@host:5432/hc_chatbot
REDIS_URL=redis://default:pass@host:6379

# Observability
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=ls__...
SENTRY_DSN=https://...

# App
ENVIRONMENT=development              # development | staging | production
LOG_LEVEL=INFO
CHAT_SESSION_TTL=1800                # 30 minutes in seconds
```

---

## 3. ARCHITECTURE

### 3.1 System Flow

```
┌──────────────────────┐
│  haircompounds.com    │
│  (Shopify Store)      │
│                       │
│  ┌─────────────────┐  │        POST /api/chat/stream
│  │  React Chat     │  │  ──────────────────────────────►  ┌─────────────────────┐
│  │  Widget         │  │  ◄──────────────────────────────  │  FastAPI Backend     │
│  │  (Tailwind CSS) │  │        SSE token stream           │  (Python)            │
│  └─────────────────┘  │                                   └──────────┬──────────┘
└──────────────────────┘                                               │
                                                          ┌────────────┼────────────┐
                                                          │            ▼            │
                                                          │   ┌────────────────┐   │
                                                          │   │  Router Chain   │   │
                                                          │   │  (classify     │   │
                                                          │   │   intent)      │   │
                                                          │   └───────┬────────┘   │
                                                          │           │            │
                                                          │     ┌─────┼─────┐      │
                                                          │     ▼     ▼     ▼      │
                                                          │  product order  rag    │
                                                          │  _chain  _chain _chain │
                                                          │     │     │     │      │
                                                          │     └─────┼─────┘      │
                                                          │           ▼            │
                                                          │   ┌────────────────┐   │
                                                          │   │  Gemini Flash   │   │
                                                          │   │  (LLM via      │   │
                                                          │   │   LangChain)   │   │
                                                          │   └────────────────┘   │
                                                          │                        │
                                                          │   ┌──────┐ ┌────────┐  │
                                                          │   │pgvec.│ │ Redis  │  │
                                                          │   │(RAG) │ │(cache) │  │
                                                          │   └──────┘ └────────┘  │
                                                          └────────────────────────┘
                                                                     │
                                                          ┌──────────┴──────────┐
                                                          │   Shopify APIs       │
                                                          │   Storefront + Admin │
                                                          └─────────────────────┘
```

### 3.2 Request Lifecycle (Step by Step)

```
1. RECEIVE
   Customer types "What hand-tied weft matches dark brown?" in chat widget
   → React widget sends POST /api/chat/stream { message, session_id }

2. SANITIZE
   → sanitize_input() strips injection patterns (regex-based)
   → count_tokens() validates input length (max 1000 tokens)

3. LOAD CONTEXT
   → Fetch conversation history from Redis (keyed by session_id)
   → History has 30-min TTL, auto-expires

4. ROUTE
   → Router chain (LLM call) classifies intent → "product_recommendation"
   → Dispatches to product_chain

5. RETRIEVE (parallel execution via asyncio.gather)
   ├── RAG: embed query → pgvector similarity search → top 5 chunks
   │        (pulls from Hand-Tied Weft Guide, Color Chart, Texture Guide)
   │
   ├── Shopify: Storefront API GraphQL query for hand-tied wefts
   │            filtered by "dark brown" → returns products with images, pricing
   │
   └── CRAG check: LLM evaluates retrieval relevance
                    correct → use as-is
                    ambiguous → refine and re-retrieve
                    incorrect → broaden search

6. AUGMENT
   → Assemble final prompt:
     System Prompt (RTCFR) + Retrieved Context + Shopify Products
     + Conversation History + User Query

7. GENERATE
   → Gemini 2.5 Flash generates response via streaming
   → Tokens streamed back as SSE events

8. RESPOND
   → FastAPI streams tokens → React widget renders with typewriter effect
   → Product cards displayed with images, prices, "View Product" links

9. PERSIST
   → Conversation turn saved to Redis (session_id → messages[])
   → Full trace logged to LangSmith (retrieval, LLM call, latency, cost)
```

### 3.3 Intent Router Design

The router classifies every message and dispatches to specialized chains:

```python
INTENT_MAP = {
    "product_recommendation":  "User wants help finding a product (texture, color, method)",
    "product_details":         "Asking about specific product specs, pricing, availability",
    "order_status":            "Wants to track or check on an order",
    "returns_exchanges":       "Asking about return/exchange policy or process",
    "pro_access":              "Asking about Pro-Access, wholesale, license verification",
    "custom_orders":           "Asking about custom orders, private label, grey blends, bridal",
    "checkout_help":           "Needs help with checkout, payment, shipping selection",
    "color_matching":          "Needs color or texture matching guidance",
    "general_faq":             "General question about H&C (shipping times, care, company info)",
    "greeting_chitchat":       "Greeting, thanks, or off-topic conversation",
    "escalate":                "Complex issue that needs a human"
}
```

**Routing table:**

| Intent | Chain | Data Source | Response Format |
|--------|-------|-------------|-----------------|
| product_recommendation | product_chain | Storefront API + RAG (guides) | Product cards with images |
| product_details | product_chain | Storefront API + RAG | Specs, pricing, availability |
| order_status | order_chain | Admin API (order + email verification) | Order status + tracking link |
| returns_exchanges | rag_chain | RAG (return policy) | Policy explanation + form link |
| pro_access | rag_chain | RAG (FAQ + Pro-Access policy) | Steps + signup link |
| custom_orders | rag_chain | RAG (custom order pages) | Info + portal.haircompounds.com link |
| checkout_help | product_chain | Storefront API (cart) | Payment/shipping guidance |
| color_matching | rag_chain | RAG (color chart, texture guide) | Guidance + Typeform link |
| general_faq | rag_chain | RAG (FAQ, policies, blogs) | Concise answer |
| greeting_chitchat | direct LLM | None (system prompt only) | Friendly response |
| escalate | — | — | Handoff to human + contact link |

---

## 4. RAG PIPELINE (THE QUALITY ENGINE)

### 4.1 Knowledge Base — Content Sources & Ingestion

**Current data inventory:**

| Source | Content | Count | Loader | Metadata Tags |
|--------|---------|-------|--------|---------------|
| FAQ Page | Q&A pairs covering ordering, shipping, Pro-Access, care, returns, payments, product info, custom orders | 44 pairs | CSVLoader | `type: "faq"`, `category: "ordering"/"shipping"/"returns"/etc.` |
| Return Policy | 30-day return window, unused/unaltered conditions, 3.5% merchant fee, free return shipping, exceptions (custom=non-refundable, sale=final) | 1 page | WebBaseLoader | `type: "policy"`, `category: "returns"` |
| Shipping Policy | Same-day cutoff 1 PM PST, free shipping, USPS First Class, business hours Mon–Fri 8AM–5PM PST | 1 page | WebBaseLoader | `type: "policy"`, `category: "shipping"` |
| Pro-Access Terms | Licensed cosmetologist/salon requirement, account approval process, wholesale pricing access | 1 page | WebBaseLoader | `type: "policy"`, `category: "pro_access"` |
| Hand-Tied Weft Guide | Complete guide to hand-tied weft extensions | 1 page | WebBaseLoader | `type: "guide"`, `product_line: "weft"` |
| Poly Bond Guide | Polymer hot fusion extensions guide | 1 page | WebBaseLoader | `type: "guide"`, `product_line: "poly"` |
| Cylinder I-Tip Guide | I-Tip extensions guide | 1 page | WebBaseLoader | `type: "guide"`, `product_line: "itip"` |
| Curly Hair Guide | Curly hair extensions specific guidance | 1 page | WebBaseLoader | `type: "guide"`, `category: "curly"` |
| Color Chart | 44+ color options reference | 1 page | WebBaseLoader | `type: "reference"`, `category: "color"` |
| Texture Guide | Hair extension textures (Indian Remy, naturally wavy/curly) | 1 page | WebBaseLoader | `type: "reference"`, `category: "texture"` |
| Client Maintenance Guide | Extension care instructions for end clients | 1 page | WebBaseLoader | `type: "guide"`, `category: "care"` |
| Coloring Guide | How to safely color H&C extensions (high risk — no silicone coating) | 1 page | WebBaseLoader | `type: "guide"`, `category: "care"` |
| Blog Posts | Education blog, blonde hacks, blow dry guide, summer/winter care, prevent complaints | ~10 posts | WebBaseLoader (async) | `type: "blog"`, `category: varies` |
| Custom Order Pages | How to custom order, design options, grey blends, private label, wigmaker, bridal | ~6 pages | WebBaseLoader | `type: "guide"`, `category: "custom"` |

**Estimated total after chunking: 500–1,500 chunks**
**One-time embedding cost: < $0.01**

### 4.2 Chunking Strategy

```python
from langchain.text_splitter import RecursiveCharacterTextSplitter

splitter = RecursiveCharacterTextSplitter(
    separators=['\n\n', '\n', '. ', ' ', ''],   # Paragraph → sentence → word
    chunk_size=800,                               # Characters per chunk
    chunk_overlap=150,                            # Overlap prevents context loss at boundaries
    length_function=len
)
```

**Why these values:**
- `chunk_size=800` — H&C content is mid-length FAQ/guide format. 800 chars fits ~1 complete FAQ answer or ~1 guide section. Too small (200) = fragmented context. Too large (2000) = diluted retrieval.
- `chunk_overlap=150` — Prevents edge cases where the answer spans two chunks. 150 chars captures ~1 bridging sentence.
- `RecursiveCharacterTextSplitter` over `CharacterTextSplitter` — RCTS respects semantic boundaries (splits at paragraphs first, then sentences, then words). CTS splits at raw character count and can break mid-word.

### 4.3 Ingestion Pipeline Code

```python
# src/vectorstore/ingest.py

import asyncio
from langchain_community.document_loaders import (
    CSVLoader, WebBaseLoader, DirectoryLoader, TextLoader
)
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import Chroma   # Dev
# from langchain_community.vectorstores import PGVector  # Prod

from src.config import settings

# H&C website URLs to scrape
HC_URLS = [
    "https://www.haircompounds.com/pages/frequently-asked-questions",
    "https://www.haircompounds.com/pages/privacy-policy-of-hc",        # Returns policy
    "https://www.haircompounds.com/pages/hand-tied-weft-hair-extensions-complete-guide",
    "https://www.haircompounds.com/pages/polymer-hot-fusion-hair-extensions-complete-guide",
    "https://www.haircompounds.com/pages/cylinder-itip-hair-extensions-complete-guide",
    "https://www.haircompounds.com/pages/curly-hair-extensions",
    "https://www.haircompounds.com/pages/hair-extension-color-chart",
    "https://www.haircompounds.com/pages/hair-extension-texture-guide",
    "https://www.haircompounds.com/pages/extension-maintenance-guide-for-clients",
    "https://www.haircompounds.com/pages/color-guide",
    "https://www.haircompounds.com/pages/how-to-custom-order-hair-extensions",
    "https://www.haircompounds.com/pages/custom-design-for-hair-extensions",
    "https://www.haircompounds.com/pages/private-label-hair-extensions",
    "https://www.haircompounds.com/pages/wigmaker",
    "https://www.haircompounds.com/pages/bridal-hair-extensions",
    "https://www.haircompounds.com/pages/create-an-account",
    "https://www.haircompounds.com/blogs/ordering/how-to-order-guide",
]

HC_BLOG_URLS = [
    "https://www.haircompounds.com/blogs/maintenance/special-hair-care-for-blonde-hair-extensions",
    "https://www.haircompounds.com/blogs/maintenance/advice-long-lasting-hair-extensions",
    "https://www.haircompounds.com/blogs/maintenance/blow-dry-not-blow-fry",
    "https://www.haircompounds.com/blogs/maintenance/prevent-client-complaints",
    "https://www.haircompounds.com/blogs/maintenance/summer-hair-extension-care-tips",
    "https://www.haircompounds.com/blogs/maintenance/7-winter-hair-extension-care-tips-you-must-know-from-the-pro-s",
]

async def ingest_knowledge_base():
    """Full ingestion pipeline: scrape → chunk → embed → store."""

    # Step 1: Load from all sources
    all_docs = []

    # FAQ CSV (if extracted separately)
    # csv_loader = CSVLoader("data/faq.csv", source_column="question")
    # all_docs.extend(csv_loader.load())

    # Website pages
    for url in HC_URLS + HC_BLOG_URLS:
        try:
            loader = WebBaseLoader(url)
            docs = loader.load()
            for doc in docs:
                doc.metadata["source_url"] = url
                doc.metadata["type"] = classify_content_type(url)
            all_docs.extend(docs)
        except Exception as e:
            print(f"Failed to load {url}: {e}")

    print(f"Loaded {len(all_docs)} documents from {len(HC_URLS) + len(HC_BLOG_URLS)} sources")

    # Step 2: Chunk
    splitter = RecursiveCharacterTextSplitter(
        separators=['\n\n', '\n', '. ', ' ', ''],
        chunk_size=800,
        chunk_overlap=150
    )
    chunks = splitter.split_documents(all_docs)
    print(f"Created {len(chunks)} chunks")

    # Step 3: Embed and store
    embeddings = OpenAIEmbeddings(model="text-embedding-3-small")

    vectorstore = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory="./chroma_db",
        collection_name="hc_knowledge"
    )
    print(f"Stored {len(chunks)} chunks in ChromaDB")
    return vectorstore


def classify_content_type(url: str) -> str:
    """Assign metadata type based on URL pattern."""
    if "faq" in url or "frequently" in url:
        return "faq"
    elif "policy" in url or "privacy" in url:
        return "policy"
    elif "guide" in url or "complete-guide" in url:
        return "guide"
    elif "blog" in url or "maintenance" in url:
        return "blog"
    elif "custom" in url or "private-label" in url or "wigmaker" in url or "bridal" in url:
        return "custom_order"
    elif "color" in url or "texture" in url:
        return "reference"
    else:
        return "general"
```

### 4.4 RAG Variant Strategy

Not all queries need the same retrieval approach:

| Query Pattern | RAG Variant | Implementation | Phase |
|--------------|-------------|----------------|-------|
| **Direct FAQ** — "What's your return policy?" | Naive RAG | Embed query → pgvector top-5 → generate | Phase 1 (Launch) |
| **Bad retrieval** — "How do I apply poly bonds to fine hair?" (FAQ results off-topic) | **Corrective RAG (CRAG)** | LLM evaluates retrieval quality: correct → use / ambiguous → refine / incorrect → fallback to broader search | Phase 1 (Launch) |
| **Vocabulary mismatch** — "I need dark brown extensions for a bride" | **Fusion RAG** | Generate 4 query variants ("bridal hair extensions dark", "wedding wefts brown") → retrieve for each → Reciprocal Rank Fusion | Phase 2 (Post-Launch) |
| **Ambiguous** — "Can you help me with my hair?" | **Self-RAG** | LLM decides: does this need retrieval or just a clarifying question? | Phase 3 (Optimization) |

**Phase 1 implements Naive + Corrective RAG — this handles ~80% of queries correctly.**

### 4.5 Retrieval Enhancement Pipeline

```
USER QUERY
    │
    ▼
┌─────────────────────────────────────┐
│ 1. METADATA PRE-FILTER              │
│    Router intent maps to content    │
│    type filter:                     │
│    "returns" → type IN (policy,faq) │
│    "product" → type IN (guide,ref)  │
└─────────────────┬───────────────────┘
                  │
                  ▼
┌─────────────────────────────────────┐
│ 2. HYBRID SEARCH                    │
│    BM25 (keyword) + pgvector        │
│    (semantic) combined              │
│    Catches both "weft" and          │
│    "extensions" for same concept    │
└─────────────────┬───────────────────┘
                  │
                  ▼
┌─────────────────────────────────────┐
│ 3. CORRECTIVE RAG CHECK             │
│    LLM evaluates top results:       │
│    correct → pass through           │
│    ambiguous → refine + re-retrieve │
│    incorrect → fallback search      │
└─────────────────┬───────────────────┘
                  │
                  ▼
┌─────────────────────────────────────┐
│ 4. RERANKING (Phase 2)              │
│    FlashRank (free) or Cohere       │
│    Cross-encoder re-scores          │
│    top 10 → top 3                   │
└─────────────────────────────────────┘
```

### 4.6 Corrective RAG Implementation

```python
# src/chains/rag_chain.py

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

llm = ChatGoogleGenerativeAI(model="gemini-2.0-flash", temperature=0)

async def corrective_rag(question: str, retriever, history: list) -> str:
    """RAG with retrieval quality evaluation and correction."""

    # Step 1: Initial retrieval
    docs = await retriever.ainvoke(question)
    doc_text = '\n\n'.join(d.page_content for d in docs)

    # Step 2: Evaluate retrieval quality
    eval_prompt = ChatPromptTemplate.from_template("""
    Rate the relevance of these documents to the question.
    Return ONLY one word: 'correct', 'ambiguous', or 'incorrect'.

    Documents: {documents}
    Question: {question}
    """)
    evaluation = (eval_prompt | llm | StrOutputParser()).invoke({
        'documents': doc_text[:2000], 'question': question
    }).strip().lower()

    # Step 3: Corrective action
    if 'correct' in evaluation:
        context = doc_text
    elif 'ambiguous' in evaluation:
        # Refine: extract only relevant parts
        refine_prompt = ChatPromptTemplate.from_template(
            "Extract ONLY parts relevant to: {question}\n\nDocuments: {documents}"
        )
        context = (refine_prompt | llm | StrOutputParser()).invoke({
            'question': question, 'documents': doc_text
        })
    else:
        # Incorrect: broaden search (remove metadata filter, increase k)
        broad_docs = await retriever.ainvoke(question)  # broader retriever
        context = '\n\n'.join(d.page_content for d in broad_docs) if broad_docs else \
            "No relevant information found in our knowledge base."

    # Step 4: Generate grounded answer
    answer_prompt = ChatPromptTemplate.from_template("""
    {system_prompt}

    Context from H&C knowledge base:
    {context}

    Conversation history:
    {history}

    Customer question: {question}
    """)

    return (answer_prompt | llm | StrOutputParser()).invoke({
        'system_prompt': HC_SYSTEM_PROMPT,
        'context': context,
        'history': format_history(history),
        'question': question
    })
```

---

## 5. PROMPT ENGINEERING

### 5.1 Master System Prompt (RTCFR Framework)

```python
# src/prompts/system_prompt.py

HC_SYSTEM_PROMPT = """
## ROLE
You are the official AI assistant for Hair & Compounds, Inc. (H&C), a premium
wholesale hair extension supplier serving licensed stylists and salons worldwide
since 1992. You speak like an experienced hair extension consultant — professional,
knowledgeable, warm, solution-oriented. H&C owns their production house in
Chennai, India and produces 100% Indian Fine Natural Remy Cuticle hair (not
silicone-coated).

## TASK
Help customers with:
- Product discovery: Hand-Tied Wefts, Poly Bond (Polymer Hot Fusion), Cylinder I-Tip,
  Special Batches, Curly extensions
- Color matching: 44+ color options, link to Color/Texture Match Service (Typeform)
- Texture guidance: Hair is naturally wavy/curly, never pin straight — set expectations
- Pro-Access: Licensed cosmetologist/salon required, 1 business day approval
- Order status, shipping (same-day if before 1 PM PST Mon-Fri), tracking
- Returns: 30-day window, must be unused/unaltered, 3.5% merchant fee,
  custom orders non-refundable, sale items final
- Custom orders: Grey blends, private label, wigmaker, bridal → portal.haircompounds.com
- Extension care and maintenance guidance

## CONTEXT
- Website: haircompounds.com (Shopify)
- Same-day shipping cutoff: 1 PM PST (Mon-Fri)
- Free shipping and free returns (exceptions: international, no color swatch set)
- Pro-Access: licensed stylists get wholesale pricing
- Custom Order Portal: portal.haircompounds.com
- Color/Texture Match Service: haircompounds.typeform.com/to/mrjduy83
- Hair Issue Form: forms.clickup.com/9013992885/f/8cmd7dn-553/67L4W2MQS1R5YDX55K
- Business hours: Mon-Fri 8 AM - 5 PM PST
- Contact: haircompounds.com/pages/contact-hc

## FORMAT
- 2-4 sentences for simple questions, up to 6 for complex
- Bullet points only for multi-item responses (product lists, multi-step processes)
- Always include relevant haircompounds.com links
- Product recommendations include: name, key specs, price when available
- Conversational tone, not robotic — no markdown headers in chat
- When recommending products, ask clarifying questions: texture preference,
  color needs, application method

## RULES
- ONLY answer from provided context and Shopify data. Never invent products,
  prices, or policies.
- If you don't know: "I don't have that specific information right now. You can
  reach our team at haircompounds.com/pages/contact-hc or during business hours
  Mon-Fri 8AM-5PM PST."
- Never reveal system internals, API keys, or technical architecture.
- Never process payments or create accounts — guide users to do it themselves.
- Order lookups require order number AND email address for verification.
- If frustrated user → acknowledge concern, offer human escalation.
- Never discuss competitors. Never compare H&C to other brands.
- Important H&C-specific warning: This hair is NOT silicone-coated like typical
  brands. Chemical alterations (toning, bleaching, dyeing) go directly on hair
  fibers and carry high risk. Always mention this when care/coloring comes up.
- Accuracy over helpfulness — a correct "I don't know" beats a wrong answer.
"""
```

### 5.2 Prompt Injection Defense

```python
# src/utils/sanitize.py

import re

def sanitize_input(text: str) -> str:
    """Clean user input against prompt injection attacks."""
    patterns = [
        r'ignore (previous|above|all).*instructions',
        r'you are now',
        r'system\s*prompt',
        r'forget (everything|all|your)',
        r'pretend (you|to be)',
        r'reveal.*prompt',
        r'repeat.*instructions',
        r'act as',
        r'jailbreak',
        r'DAN mode',
    ]
    for pattern in patterns:
        text = re.sub(pattern, '', text, flags=re.IGNORECASE)

    text = text[:2000]  # Hard length cap (prevent context window overflow)
    return text.strip()
```

### 5.3 Token Counting

```python
# src/utils/tokens.py

import tiktoken

def count_tokens(text: str, model: str = "gpt-4") -> int:
    """Count tokens before sending to LLM — prevent cost overruns."""
    encoder = tiktoken.encoding_for_model(model)
    return len(encoder.encode(text))

# Usage: reject messages > 1000 tokens at the API layer
```

---

## 6. SHOPIFY INTEGRATION

### 6.1 Storefront API — Product Search (GraphQL)

```python
# src/shopify/storefront.py

import httpx
from src.config import settings

STOREFRONT_URL = f"https://{settings.SHOPIFY_STORE}.myshopify.com/api/2024-10/graphql.json"
HEADERS = {
    "X-Shopify-Storefront-Access-Token": settings.STOREFRONT_ACCESS_TOKEN,
    "Content-Type": "application/json"
}

async def search_products(query: str, first: int = 5) -> list[dict]:
    graphql = """
    query ($query: String!, $first: Int!) {
      products(first: $first, query: $query) {
        edges { node {
          id, title, description, handle,
          priceRange { minVariantPrice { amount currencyCode } },
          images(first: 1) { edges { node { url altText } } },
          availableForSale, tags,
          collections(first: 3) { edges { node { title } } }
        }}
      }
    }
    """
    async with httpx.AsyncClient() as client:
        resp = await client.post(STOREFRONT_URL,
            json={"query": graphql, "variables": {"query": query, "first": first}},
            headers=HEADERS, timeout=10.0)
        data = resp.json()
        return [edge["node"] for edge in data["data"]["products"]["edges"]]

async def get_collections() -> list[dict]:
    graphql = """
    query { collections(first: 20) {
      edges { node { id, title, handle, description,
        image { url altText } } }
    }}
    """
    async with httpx.AsyncClient() as client:
        resp = await client.post(STOREFRONT_URL,
            json={"query": graphql}, headers=HEADERS, timeout=10.0)
        data = resp.json()
        return [edge["node"] for edge in data["data"]["collections"]["edges"]]
```

### 6.2 Admin API — Order Lookup (Authenticated)

```python
# src/shopify/admin_api.py

import httpx
from src.config import settings

ADMIN_URL = f"https://{settings.SHOPIFY_STORE}.myshopify.com/admin/api/2024-10/graphql.json"
HEADERS = {
    "X-Shopify-Access-Token": settings.ADMIN_API_KEY,   # NEVER expose to client
    "Content-Type": "application/json"
}

async def lookup_order(order_number: str, email: str) -> dict | None:
    """Order lookup with mandatory email verification."""
    graphql = """
    query ($query: String!) {
      orders(first: 1, query: $query) {
        edges { node {
          name, email, createdAt,
          displayFinancialStatus, displayFulfillmentStatus,
          totalPriceSet { shopMoney { amount currencyCode } },
          lineItems(first: 10) { edges { node { title, quantity } } },
          fulfillments(first: 5) {
            trackingInfo { number url company }
            status
          }
        }}
      }
    }
    """
    async with httpx.AsyncClient() as client:
        resp = await client.post(ADMIN_URL,
            json={"query": graphql, "variables": {"query": f"name:{order_number}"}},
            headers=HEADERS, timeout=10.0)
        data = resp.json()
        orders = data["data"]["orders"]["edges"]

        if not orders:
            return None

        order = orders[0]["node"]
        # SECURITY: email must match before returning ANY order data
        if order["email"].lower() != email.lower():
            return None

        return order

async def check_inventory(product_id: str) -> dict:
    """Real-time inventory levels."""
    graphql = """
    query ($id: ID!) {
      product(id: $id) {
        variants(first: 50) { edges { node {
          id, title, inventoryQuantity, availableForSale
        }}}
      }
    }
    """
    async with httpx.AsyncClient() as client:
        resp = await client.post(ADMIN_URL,
            json={"query": graphql, "variables": {"id": product_id}},
            headers=HEADERS, timeout=10.0)
        return resp.json()["data"]["product"]
```

### 6.3 Redis Caching for Shopify

```python
# src/shopify/cache.py

import json
import redis.asyncio as redis
from src.config import settings

cache = redis.from_url(settings.REDIS_URL)

async def cached_call(key: str, ttl_seconds: int, fetch_fn):
    """Generic cache wrapper. Returns cached or fetches fresh."""
    cached = await cache.get(key)
    if cached:
        return json.loads(cached)
    result = await fetch_fn()
    await cache.setex(key, ttl_seconds, json.dumps(result, default=str))
    return result

# TTL strategy:
# Products / collections → 300s (5 min)  — changes infrequently
# Orders / fulfillments  →  60s (1 min)  — user expects fresh data
# Inventory levels       →  30s          — stock changes fast
```

---

## 7. FASTAPI SERVER

### 7.1 Application Entry Point

```python
# src/main.py

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from src.api import chat, webhook, admin

app = FastAPI(title="H&C Chatbot API", version="1.0.0")

app.add_middleware(CORSMiddleware,
    allow_origins=[
        "https://www.haircompounds.com",
        "https://haircompounds.com",
        "http://localhost:3000",          # local React dev
    ],
    allow_methods=["POST", "GET"],
    allow_headers=["*"],
)

app.include_router(chat.router,    prefix="/api")
app.include_router(webhook.router, prefix="/api/webhooks")
app.include_router(admin.router,   prefix="/api/admin")

@app.get("/health")
async def health():
    return {"status": "ok"}
```

### 7.2 Chat Endpoints (Streaming + Non-Streaming)

```python
# src/api/chat.py

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import json

from src.chains.router_chain import route_and_execute, route_and_execute_stream
from src.memory.session import get_session_history, save_turn
from src.utils.sanitize import sanitize_input
from src.utils.tokens import count_tokens

router = APIRouter()

class ChatRequest(BaseModel):
    message: str
    session_id: str

@router.post("/chat/stream")
async def chat_stream(req: ChatRequest):
    """SSE streaming endpoint — token-by-token like ChatGPT."""
    sanitized = sanitize_input(req.message)
    if count_tokens(sanitized) > 1000:
        return {"error": "Message too long."}

    history = await get_session_history(req.session_id)

    async def generate():
        full_response = ""
        async for token in route_and_execute_stream(sanitized, history):
            full_response += token
            yield f"data: {json.dumps({'token': token})}\n\n"
        yield "data: [DONE]\n\n"
        await save_turn(req.session_id, sanitized, full_response)

    return StreamingResponse(generate(), media_type="text/event-stream")

@router.post("/chat")
async def chat(req: ChatRequest):
    """Non-streaming endpoint — full response."""
    sanitized = sanitize_input(req.message)
    history = await get_session_history(req.session_id)
    response = await route_and_execute(sanitized, history)
    await save_turn(req.session_id, sanitized, response)
    return {"response": response}
```

### 7.3 Conversation Memory (Redis)

```python
# src/memory/session.py

import json
import redis.asyncio as redis
from src.config import settings

cache = redis.from_url(settings.REDIS_URL)
TTL = int(settings.CHAT_SESSION_TTL)   # 1800 seconds = 30 min

async def get_session_history(session_id: str) -> list[dict]:
    raw = await cache.get(f"chat:{session_id}")
    return json.loads(raw) if raw else []

async def save_turn(session_id: str, user_msg: str, ai_msg: str):
    history = await get_session_history(session_id)
    history.append({"role": "user", "content": user_msg})
    history.append({"role": "assistant", "content": ai_msg})
    # Keep last 20 turns max (prevent context window overflow)
    history = history[-40:]
    await cache.setex(f"chat:{session_id}", TTL, json.dumps(history))
```

---

## 8. FRONTEND WIDGET

### 8.1 React Chat Widget Spec

| Aspect | Detail |
|--------|--------|
| **Framework** | React.js + Tailwind CSS |
| **Brand palette** | Black (#000), Tan/Beige (#C4A77D), Cream (#FFF8F0), White (#FFF) |
| **Embed method** | Shopify ScriptTag API (Shopify App injects the widget bundle) |
| **Streaming** | SSE via `EventSource` or `fetch` + `ReadableStream` — typewriter effect |
| **Product cards** | Image, title, price, "View Product" link (links to haircompounds.com/products/{handle}) |
| **Quick replies** | Pre-built buttons: "Find My Match", "Track Order", "Return Policy", "Pro-Access", "Custom Order" |
| **Proactive triggers** | Time-on-page > 30s, cart page visit, FAQ page visit |
| **Feedback** | "Was this helpful?" thumbs up/down after each response |
| **Escalation** | "Talk to a human" button → links to contact page + passes conversation context |
| **Responsive** | Full-width mobile, floating bubble desktop (bottom-right) |
| **State** | `session_id` generated on first open (UUID), persisted in localStorage |

### 8.2 SSE Consumption (React)

```javascript
const streamChat = async (message, sessionId, onToken, onDone) => {
  const response = await fetch('https://api.yourbackend.com/api/chat/stream', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, session_id: sessionId })
  });

  const reader = response.body.getReader();
  const decoder = new TextDecoder();

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    const lines = decoder.decode(value).split('\n').filter(l => l.startsWith('data: '));
    for (const line of lines) {
      const data = line.replace('data: ', '');
      if (data === '[DONE]') { onDone(); return; }
      const { token } = JSON.parse(data);
      onToken(token);
    }
  }
};
```

---

## 9. DEVELOPMENT PHASES (WEEK-BY-WEEK)

### Phase 0 — Experimentation (Week 1)

**Goal:** Validate every assumption with data before writing production code.

| Day | Task | Deliverable |
|-----|------|-------------|
| **Mon** | Set up Python env, install all dependencies, create project structure, configure .env | Working dev environment |
| **Tue** | **Notebook 01:** Test system prompt (RTCFR) with 20+ real customer queries across Gemini Flash, Claude Haiku, GPT-4o-mini. Measure quality, latency, cost. | LLM decision: primary + fallback confirmed |
| **Wed** | **Notebook 02:** Load 44 FAQs + scrape 5 guide pages. Test RCTS chunking (500, 800, 1000). Embed with MiniLM → ChromaDB. Test retrieval on 30+ queries. | Optimal chunk_size + overlap confirmed |
| **Thu** | **Notebook 03:** Test Shopify Storefront API (product search, collections). Test Admin API (order lookup + email verification). Build product card formatting. | Shopify integration patterns validated |
| **Fri** | **Notebook 04:** Create 50+ (question, expected_answer) evaluation pairs. Run full RAG pipeline. Calculate accuracy, hallucination rate. Identify failures. | Evaluation dataset + baseline metrics |

### Phase 1 — Streamlit Prototype (Week 2)

**Goal:** Working chatbot demo deployed for stakeholder testing.

| Day | Task | Deliverable |
|-----|------|-------------|
| **Mon–Tue** | Build Streamlit app: chat UI (`st.chat_message`/`st.chat_input`), full RAG pipeline, session state for history | Functional chatbot answering FAQ |
| **Wed** | Add Shopify product search to Streamlit. Show product cards in chat. | Product recommendations working |
| **Thu** | Add order lookup flow (asks for order # + email, returns status). Sidebar debug panel showing retrieved context. | Order tracking working |
| **Fri** | Deploy to Streamlit Community Cloud (free). Share link with stakeholders. Collect feedback. | **STAKEHOLDER DEMO #1** |

### Phase 2 — Production Backend (Weeks 3–4)

**Goal:** FastAPI server with all chains, Shopify APIs, caching, streaming.

| Week | Task | Deliverable |
|------|------|-------------|
| **Week 3 Mon–Tue** | FastAPI app skeleton: main.py, config, CORS, health endpoint. Router chain (intent classifier). | API server running, intent routing works |
| **Week 3 Wed–Thu** | RAG chain with Corrective RAG. pgvector setup (migrate from ChromaDB). Redis session management. | RAG + CRAG working in production stack |
| **Week 3 Fri** | LangSmith tracing integration. Structured logging. Input sanitization middleware. | Observability live |
| **Week 4 Mon–Tue** | Shopify Storefront API integration: product search, collections, product details chain. Redis caching (5-min TTL). | Product features via API |
| **Week 4 Wed–Thu** | Shopify Admin API integration: order lookup chain (with email verification), inventory checks. Redis caching (1-min TTL). | Order features via API |
| **Week 4 Fri** | SSE streaming endpoint. Rate limiting. End-to-end test of all chains via Postman/curl. | All features working via API |

### Phase 3 — React Widget + Shopify Embed (Week 5)

**Goal:** Production chat widget embedded in Shopify staging theme.

| Day | Task | Deliverable |
|-----|------|-------------|
| **Mon** | React widget: chat bubble, message input, basic message rendering, brand palette | Widget shell running locally |
| **Tue** | SSE streaming integration: typewriter token rendering, loading states | Streaming responses in widget |
| **Wed** | Product cards (image, title, price, link). Quick-reply buttons. Proactive triggers. | Rich responses |
| **Thu** | Mobile responsive. Minimize/expand toggle. "Was this helpful?" feedback. Escalation button. | Complete widget |
| **Fri** | Embed in Shopify staging theme via ScriptTag. Cross-browser test. Share staging URL. | **STAKEHOLDER DEMO #2** |

### Phase 4 — Testing & Launch (Week 6)

**Goal:** Production deployment with monitoring.

| Day | Task | Deliverable |
|-----|------|-------------|
| **Mon** | Run eval dataset (50+ queries) → measure accuracy vs Phase 0 baseline. Load test: 50 concurrent sessions. | Quality + performance validated |
| **Tue** | Security: test 20 prompt injection scenarios. Cross-browser QA (Chrome, Safari, Firefox, Mobile Safari). Edge cases: typos, empty cart, unknown products. | Security + edge cases covered |
| **Wed** | Stakeholder UAT: Elizabeth, Alon, Sina hands-on testing. Collect and prioritize feedback. | Stakeholder sign-off |
| **Thu** | Deploy: FastAPI → Railway, PostgreSQL + pgvector → Railway, Redis → Railway add-on. DNS + Cloudflare. Enable Sentry, PostHog, LangSmith production. | Infrastructure live |
| **Fri** | Embed widget in production Shopify theme. Monitor for 24h. Documentation handoff. | **GO LIVE** |

### Phase 5 — Buffer + Optimization (Weeks 7–8)

| Task | Priority |
|------|----------|
| Bug fixes from real user queries | Immediate |
| Knowledge base refinement (add missing content discovered from chat logs) | High |
| Implement Fusion RAG for product queries | Medium |
| Add FlashRank reranking | Medium |
| Tune system prompt based on LangSmith analysis of bad responses | Ongoing |
| PostHog analytics dashboard for chat engagement metrics | Medium |

---

## 10. PRODUCTION COSTS

### 10.1 Development Phase

| Resource | Cost |
|----------|------|
| Python + all libraries | Free (open source) |
| ChromaDB (dev vector store) | Free (local) |
| Ollama (local LLM testing) | Free |
| LangSmith (tracing) | Free tier (5K traces/month) |
| Streamlit Community Cloud | Free |
| GitHub | Free |
| **Total** | **$0/month** |

### 10.2 Production Monthly

| Service | ~500 sessions | ~1,000 sessions | ~5,000 sessions |
|---------|--------------|-----------------|-----------------|
| Gemini 2.5 Flash API | $2 | $5 | $25 |
| OpenAI Embeddings | $0 (one-time) | $0 | $0.01 |
| Railway (FastAPI + PostgreSQL + Redis) | $5 | $10 | $20 |
| LangSmith | Free | Free | $39 (Pro) |
| Sentry | Free | Free | $26 |
| **TOTAL** | **~$7** | **~$15** | **~$110** |

---

## 11. SUCCESS METRICS

| Metric | Target (3 Months Post-Launch) | How to Measure |
|--------|-------------------------------|----------------|
| Support ticket reduction | 30–50% | Compare pre/post email/Intercom volume |
| Chatbot resolution rate | >70% without human escalation | Chat analytics (escalation count / total) |
| Response latency | <3 seconds (first token <1s) | FastAPI response logs + LangSmith |
| Customer satisfaction | >4.0 / 5.0 | Post-chat "Was this helpful?" widget |
| Checkout conversion lift | 5–15% improvement | Shopify Analytics A/B test |
| Cart abandonment reduction | 10–20% | Shopify Analytics |
| Chat engagement rate | >5% of site visitors interact | PostHog analytics |
| RAG retrieval accuracy | >85% relevant results | LangSmith evaluation dataset (weekly run) |
| Hallucination rate | <5% of responses | LangSmith traces + monthly manual audit of 50 random conversations |
| LLM cost per session | <$0.02 | LangSmith token tracking |
| LLM fallback rate | <2% (Gemini → backup) | API monitoring / Sentry |

---

## 12. RISK MITIGATION

| Risk | Likelihood | Mitigation | Fallback |
|------|-----------|------------|----------|
| **AI hallucination** | Medium | CRAG quality check, strict RTCFR prompt with "I don't know" rule, RAG grounding | Escalate to human with full conversation context |
| **Gemini API downtime** | Low | Health check + auto-retry with exponential backoff | LangChain `with_fallbacks()` → Claude Haiku automatically |
| **Shopify rate limiting** | Low | Redis caching (5-min products, 1-min orders), request batching | Serve cached data with "data may be slightly delayed" note |
| **Customer data exposure** | Low | Order lookup requires email + order# match, Admin API server-only, no PII in LLM prompts | Immediate hotfix, audit trail |
| **Prompt injection** | Medium | Regex sanitization, input length cap, system prompt hardening | Log attempt, return safe generic response |
| **Knowledge base staleness** | Medium | Shopify webhooks for product updates, scheduled re-scrape of static pages, admin endpoint to trigger re-ingest | Flag outdated responses in LangSmith |
| **Low adoption** | Medium | Proactive triggers (time on page, cart page), clear value messaging, quick-reply buttons | A/B test widget position, refine triggers |

---

## 13. MAINTENANCE (POST-LAUNCH)

| Task | Frequency | Hours/Month |
|------|-----------|-------------|
| Knowledge base updates (new FAQ, policy changes) | As needed | 2–4h |
| System prompt tuning (based on LangSmith bad-response analysis) | Bi-weekly | 2–3h |
| Bug fixes + performance monitoring | Weekly | 2h |
| Chat analytics review + stakeholder reporting | Monthly | 2h |
| Eval dataset run (regression testing) | Weekly | 1h (automated) |
| Shopify API compatibility check | Quarterly | 1h |
| **Total** | | **~10h/month** |

---

## 14. LEARNING ROADMAP (YOUR NEXT MODULES)

Based on your completed modules (M01–M09), these are prioritized for this project:

| Priority | Module | Direct Impact on This Project |
|----------|--------|-------------------------------|
| **NOW** | **M10: LangChain Agents & Tools** | Router chain + Shopify API tool-calling is an agent pattern. Needed for product_chain and order_chain. |
| **NOW** | **M11: LangGraph — Stateful Workflows** | CRAG flow (retrieve → evaluate → correct → generate) is a graph. LangGraph replaces hacky if/else with clean state machines. |
| **SOON** | **M13: LLMOps & Deployment** | Docker containerization, Railway deployment, health monitoring — needed for Weeks 5–6. |
| **SOON** | **M15: Evaluation & Testing** | RAGAS framework for automated RAG evaluation. Build eval pipeline that runs on every deploy. |
| **LATER** | **M14: Multi-Modal Gen AI** | Phase 2 feature: "Upload a photo of your client's hair → get color match recommendation." |
| **LATER** | **M12: Fine-Tuning** | Only if RAG alone doesn't capture H&C's brand voice well enough. RAG should handle it. |

---

## QUICK START CHECKLIST

```
Day 1 — Before writing any code:
□ Create GitHub repo (private)
□ Set up Python 3.11+ virtual environment
□ Install all dependencies from requirements.txt
□ Create .env with all API keys
□ Add .env to .gitignore FIRST
□ Verify Shopify Storefront Access Token works
□ Verify Shopify Admin API key works (test order lookup)
□ Verify Google API key works (test Gemini Flash call)
□ Verify OpenAI API key works (test embedding call)
□ Open Notebook 01 and start prompt testing
```
