"""Content ingestion pipeline: scrape → chunk → embed → store."""

import asyncio

from langchain_community.document_loaders import CSVLoader, WebBaseLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

from src.config import settings
from src.vectorstore.embeddings import get_embeddings
from src.utils.logger import logger


# H&C website URLs to scrape
HC_URLS = [
    "https://www.haircompounds.com/pages/frequently-asked-questions",
    "https://www.haircompounds.com/pages/privacy-policy-of-hc",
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


def get_category_from_url(url: str) -> str:
    """Extract category from URL for metadata filtering."""
    if "faq" in url or "frequently" in url:
        return "faq"
    elif "return" in url or "privacy" in url:
        return "returns"
    elif "shipping" in url:
        return "shipping"
    elif "weft" in url or "hand-tied" in url:
        return "weft"
    elif "poly" in url or "fusion" in url:
        return "poly_bond"
    elif "itip" in url or "i-tip" in url:
        return "itip"
    elif "curly" in url:
        return "curly"
    elif "color" in url:
        return "color"
    elif "texture" in url:
        return "texture"
    elif "maintenance" in url or "care" in url:
        return "care"
    elif "custom" in url or "private-label" in url or "wigmaker" in url or "bridal" in url:
        return "custom"
    elif "order" in url:
        return "ordering"
    elif "account" in url or "create" in url:
        return "pro_access"
    elif "blonde" in url:
        return "care"
    elif "summer" in url or "winter" in url:
        return "care"
    else:
        return "general"


async def load_web_documents() -> list[Document]:
    """Load all H&C web pages and blog posts."""
    all_docs = []

    for url in HC_URLS + HC_BLOG_URLS:
        try:
            loader = WebBaseLoader(url)
            docs = loader.load()
            for doc in docs:
                doc.metadata["source_url"] = url
                doc.metadata["type"] = classify_content_type(url)
                doc.metadata["category"] = get_category_from_url(url)
            all_docs.extend(docs)
            logger.info(f"Loaded: {url}")
        except Exception as e:
            logger.error(f"Failed to load {url}: {e}")

    logger.info(f"Loaded {len(all_docs)} documents from {len(HC_URLS) + len(HC_BLOG_URLS)} sources")
    return all_docs


def load_faq_csv(csv_path: str = "data/faq.csv") -> list[Document]:
    """Load FAQ data from CSV if available."""
    try:
        loader = CSVLoader(csv_path, source_column="question")
        docs = loader.load()
        for doc in docs:
            doc.metadata["type"] = "faq"
            doc.metadata["category"] = "faq"
        logger.info(f"Loaded {len(docs)} FAQ entries from CSV")
        return docs
    except FileNotFoundError:
        logger.warning(f"FAQ CSV not found at {csv_path}, skipping")
        return []


def chunk_documents(documents: list[Document]) -> list[Document]:
    """Split documents into chunks using recursive character splitting."""
    splitter = RecursiveCharacterTextSplitter(
        separators=['\n\n', '\n', '. ', ' ', ''],
        chunk_size=800,
        chunk_overlap=150,
        length_function=len,
    )
    chunks = splitter.split_documents(documents)
    logger.info(f"Created {len(chunks)} chunks from {len(documents)} documents")
    return chunks


async def ingest_knowledge_base() -> None:
    """Full ingestion pipeline: scrape → chunk → embed → store."""
    # Step 1: Load from all sources
    web_docs = await load_web_documents()
    faq_docs = load_faq_csv()
    all_docs = web_docs + faq_docs

    if not all_docs:
        logger.error("No documents loaded — aborting ingestion")
        return

    # Step 2: Chunk
    chunks = chunk_documents(all_docs)

    # Step 3: Embed and store
    embeddings = get_embeddings()

    if settings.is_production:
        from langchain_community.vectorstores import PGVector
        PGVector.from_documents(
            documents=chunks,
            embedding=embeddings,
            connection_string=settings.DATABASE_URL,
            collection_name="hc_knowledge",
            pre_delete_collection=True,
        )
        logger.info(f"Stored {len(chunks)} chunks in PGVector")
    else:
        from langchain_community.vectorstores import Chroma
        Chroma.from_documents(
            documents=chunks,
            embedding=embeddings,
            persist_directory="./chroma_db",
            collection_name="hc_knowledge",
        )
        logger.info(f"Stored {len(chunks)} chunks in ChromaDB")


if __name__ == "__main__":
    asyncio.run(ingest_knowledge_base())
