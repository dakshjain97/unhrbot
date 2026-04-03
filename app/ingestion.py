import uuid
from pathlib import Path

import pdfplumber
import chromadb
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import settings
from app.embedder import embed

CHUNK_SIZE = 700
CHUNK_OVERLAP = 100
COLLECTION_NAME = "hr_documents"

_splitter = RecursiveCharacterTextSplitter(
    chunk_size=CHUNK_SIZE,
    chunk_overlap=CHUNK_OVERLAP,
    separators=["\n\n", "\n", ".", " "],
)


def _get_chroma_collection() -> chromadb.Collection:
    client = chromadb.PersistentClient(path=str(settings.chroma_db_dir))
    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )


def extract_text_from_pdf(pdf_path: Path) -> str:
    text_parts = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
    return "\n\n".join(text_parts)


def ingest_client(client_id: str, verbose: bool = True) -> dict:
    """
    Ingest all PDFs from documents/<client_id>/ into ChromaDB.
    Re-ingesting a client deletes its old chunks first (clean re-index).
    Returns a summary dict.
    """
    client_docs_dir = settings.documents_dir / client_id
    if not client_docs_dir.exists():
        raise FileNotFoundError(f"No documents folder found for client: {client_id}")

    pdf_files = list(client_docs_dir.glob("*.pdf"))
    if not pdf_files:
        raise ValueError(f"No PDF files found in {client_docs_dir}")

    collection = _get_chroma_collection()

    # Delete existing chunks for this client before re-indexing
    existing = collection.get(where={"client_id": client_id})
    if existing["ids"]:
        collection.delete(ids=existing["ids"])
        if verbose:
            print(f"  Deleted {len(existing['ids'])} existing chunks for {client_id}")

    total_chunks = 0

    for pdf_path in pdf_files:
        if verbose:
            print(f"  Processing: {pdf_path.name}")

        raw_text = extract_text_from_pdf(pdf_path)
        if not raw_text.strip():
            if verbose:
                print(f"    Warning: no text extracted from {pdf_path.name}, skipping.")
            continue

        chunks = _splitter.split_text(raw_text)
        if verbose:
            print(f"    → {len(chunks)} chunks")

        # Embed in batches of 32 to avoid memory issues
        batch_size = 32
        for i in range(0, len(chunks), batch_size):
            batch = chunks[i : i + batch_size]
            embeddings = embed(batch)
            ids = [str(uuid.uuid4()) for _ in batch]
            metadatas = [
                {
                    "client_id": client_id,
                    "source": pdf_path.name,
                    "chunk_index": i + j,
                }
                for j, _ in enumerate(batch)
            ]
            collection.add(
                ids=ids,
                embeddings=embeddings,
                documents=batch,
                metadatas=metadatas,
            )
        total_chunks += len(chunks)

    return {
        "client_id": client_id,
        "files_processed": len(pdf_files),
        "total_chunks": total_chunks,
    }
