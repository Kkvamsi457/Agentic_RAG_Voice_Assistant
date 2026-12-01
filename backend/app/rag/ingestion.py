"""Persistent PDF ingestion for MongoDB Atlas Vector Search.

MongoDB is the durable document store:
- documents: document metadata and GridFS file reference
- document_pages: extracted page text
- document_chunks: chunk text and citation metadata

MongoDB Atlas Vector Search is the vector index:
- embeddings are stored in document_chunks.embedding

The embedding model is loaded once per process. Ingestion is incremental by
file SHA-256; unchanged PDFs are skipped unless force=True.
"""
from __future__ import annotations

from pathlib import Path
from functools import lru_cache
import hashlib
import re
import time
from typing import Any

from bson import ObjectId

import pymupdf
from gridfs import GridFSBucket
from sentence_transformers import SentenceTransformer

from .chunking import clean_text, split_text

from ..core.config import (
    DATA_DIR,
    VECTOR_COLLECTION_NAME,
    EMBEDDING_MODEL,
    CHUNK_SIZE,
    CHUNK_OVERLAP,
    EMBEDDING_BATCH_SIZE,
    VECTOR_UPSERT_BATCH_SIZE,
)






def _mongo():
    # Import lazily to reuse the application's configured MongoDB database.
    from ..auth import db
    return db


@lru_cache(maxsize=1)
def get_embedding_model() -> SentenceTransformer:
    """Load the configured sentence-transformer once per Python process."""
    print(f"[INGEST] Loading embedding model: {EMBEDDING_MODEL}")
    return SentenceTransformer(EMBEDDING_MODEL)


def get_collection():
    """Return the MongoDB collection containing Atlas vector documents."""
    return _mongo()[VECTOR_COLLECTION_NAME]



def _ensure_mongo_indexes(db) -> None:
    db.documents.create_index("filename")
    db.documents.create_index("sha256")
    db.document_pages.create_index(
        [("document_id", 1), ("page_number", 1)],
        unique=True,
    )
    db.document_chunks.create_index(
        [("document_id", 1), ("chunk_index", 1), ("page_number", 1)],
        unique=True,
    )
    db.document_chunks.create_index("chunk_id", unique=True)


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def extract_pdf_pages(pdf_path: Path) -> list[dict[str, Any]]:
    """Extract page text and page-local chunks from a PDF."""
    pages: list[dict[str, Any]] = []
    with pymupdf.open(pdf_path) as document:
        for page_number, page in enumerate(document, start=1):
            page_text = clean_text(page.get_text("text"))
            if not page_text:
                continue

            chunks = split_text(page_text)
            pages.append({
                "page_number": page_number,
                "text": page_text,
                "chunks": chunks,
            })
    return pages


def extract_pdf(pdf_path: Path) -> list[dict[str, Any]]:
    """Compatibility helper returning the flattened chunk records."""
    records = []
    for page in extract_pdf_pages(pdf_path):
        for chunk_index, chunk in enumerate(page["chunks"]):
            records.append({
                "text": chunk,
                "source_doc": pdf_path.name,
                "page_number": page["page_number"],
                "section_heading": None,
                "chunk_index": chunk_index,
            })
    return records


def _store_original_pdf(db, pdf_path: Path, document_id: str, sha256: str):
    """Store the original PDF in GridFS, avoiding MongoDB's 16 MB document limit."""
    bucket = GridFSBucket(db, bucket_name="document_files")

    with pdf_path.open("rb") as source:
        upload = bucket.open_upload_stream(
            pdf_path.name,
            metadata={
                "document_id": document_id,
                "sha256": sha256,
                "content_type": "application/pdf",
            },
        )
        try:
            for block in iter(lambda: source.read(1024 * 1024), b""):
                upload.write(block)
        finally:
            upload.close()

    # Keep the previous copy until the replacement upload has completed.
    for old_file in bucket.find({"metadata.document_id": document_id}):
        if old_file._id != upload._id:
            bucket.delete(old_file._id)
    return upload._id


def _remove_old_document_index(db, collection, document_id: str, filename: str):
    """Remove only this document's old chunks; never wipe the whole collection."""
    # New records are filtered by document_id. The source_doc filter also
    # migrates legacy vectors created before MongoDB chunk persistence existed.
    # Atlas Vector Search automatically reflects changes to the collection.
    db.document_chunks.delete_many({"document_id": document_id})
    db.document_pages.delete_many({"document_id": document_id})


def _encode_in_batches(texts: list[str]) -> list[list[float]]:
    model = get_embedding_model()
    vectors: list[list[float]] = []
    for start in range(0, len(texts), EMBEDDING_BATCH_SIZE):
        batch = texts[start:start + EMBEDDING_BATCH_SIZE]
        encoded = model.encode(
            batch,
            batch_size=EMBEDDING_BATCH_SIZE,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        vectors.extend(encoded.tolist())
    return vectors


def ingest_documents(force: bool = False) -> dict[str, Any]:
    """Incrementally persist PDFs, page text, chunks and vector embeddings."""
    started = time.perf_counter()
    pdfs = sorted(DATA_DIR.glob("*.pdf"))
    if not pdfs:
        raise FileNotFoundError(f"No PDF files found in {DATA_DIR}")

    db = _mongo()
    _ensure_mongo_indexes(db)
    collection = get_collection()

    report: dict[str, Any] = {
        "documents_found": len(pdfs),
        "documents_processed": 0,
        "documents_skipped": 0,
        "chunks_indexed": 0,
        "pages_stored": 0,
        "duration_seconds": 0.0,
        "embedding_model": EMBEDDING_MODEL,
        "chunk_size_words": CHUNK_SIZE,
        "chunk_overlap_words": CHUNK_OVERLAP,
    }

    for pdf_path in pdfs:
        file_hash = _sha256_file(pdf_path)
        existing = db.documents.find_one({
            "filename": pdf_path.name,
            "is_deleted": {"$ne": True},
        })

        if existing:
            document_id = str(existing["_id"])
            vector_count = collection.count_documents({"document_id": document_id, "embedding": {"$exists": True}})
            mongo_chunk_count = db.document_chunks.count_documents({
                "document_id": document_id,
            })
            same_version_complete = (
                existing.get("sha256") == file_hash
                and existing.get("status") == "completed"
                and existing.get("gridfs_file_id") is not None
                and vector_count == existing.get("total_chunks", -1)
                and mongo_chunk_count == existing.get("total_chunks", -1)
            )
            if same_version_complete and not force:
                report["documents_skipped"] += 1
                print(f"[INGEST] Skipped unchanged document: {pdf_path.name}")
                continue
        else:
            document_id = str(ObjectId())
            existing = None

        print(f"[INGEST] Processing: {pdf_path.name}")
        document_object_id = existing["_id"] if existing else ObjectId(document_id)

        db.documents.update_one(
            {"_id": document_object_id},
            {"$set": {
                "filename": pdf_path.name,
                "file_type": "pdf",
                "file_size": pdf_path.stat().st_size,
                "sha256": file_hash,
                "embedding_model": EMBEDDING_MODEL,
                "chunk_size": CHUNK_SIZE,
                "chunk_overlap": CHUNK_OVERLAP,
                "status": "processing",
                "is_deleted": False,
                "updated_at": time.time(),
            }, "$setOnInsert": {"created_at": time.time()}},
            upsert=True,
        )

        try:
            pages = extract_pdf_pages(pdf_path)
            flat_records: list[dict[str, Any]] = []
            page_docs: list[dict[str, Any]] = []

            for page in pages:
                page_docs.append({
                    "document_id": document_id,
                    "filename": pdf_path.name,
                    "page_number": page["page_number"],
                    "text": page["text"],
                    "char_count": len(page["text"]),
                })
                for chunk_index, chunk_text in enumerate(page["chunks"]):
                    chunk_digest = hashlib.sha256(
                        (
                            f"{document_id}|{file_hash}|{page['page_number']}|"
                            f"{chunk_index}|{chunk_text}"
                        ).encode("utf-8")
                    ).hexdigest()
                    flat_records.append({
                        "chunk_id": chunk_digest,
                        "document_id": document_id,
                        "filename": pdf_path.name,
                        "source_doc": pdf_path.name,
                        "page_number": page["page_number"],
                        "chunk_index": chunk_index,
                        "text": chunk_text,
                        "section_heading": None,
                        "word_count": len(chunk_text.split()),
                        "sha256": file_hash,
                        "embedding_model": EMBEDDING_MODEL,
                    })

            if not flat_records:
                _remove_old_document_index(
                    db, collection, document_id, pdf_path.name
                )
                gridfs_file_id = _store_original_pdf(
                    db, pdf_path, document_id, file_hash
                )
                db.documents.update_one(
                    {"_id": document_object_id},
                    {"$set": {
                        "gridfs_file_id": gridfs_file_id,
                        "status": "failed",
                        "error": "No extractable text found. OCR may be required.",
                        "total_pages": len(pages),
                        "total_chunks": 0,
                    }},
                )
                print(f"[INGEST] No extractable text: {pdf_path.name}")
                continue

            # Persist source PDF and clean only this document's previous index.
            gridfs_file_id = _store_original_pdf(
                db, pdf_path, document_id, file_hash
            )
            db.documents.update_one(
                {"_id": document_object_id},
                {"$set": {"gridfs_file_id": gridfs_file_id}},
            )
            _remove_old_document_index(
                db, collection, document_id, pdf_path.name
            )

            if page_docs:
                db.document_pages.insert_many(page_docs, ordered=True)

            texts = [record["text"] for record in flat_records]
            embeddings = _encode_in_batches(texts)

            # Store vectors directly in MongoDB Atlas alongside their chunks.
            for record, vector in zip(flat_records, embeddings):
                record["embedding"] = vector
                record["embedding_dimensions"] = len(vector)
            for start in range(0, len(flat_records), VECTOR_UPSERT_BATCH_SIZE):
                collection.insert_many(flat_records[start:start + VECTOR_UPSERT_BATCH_SIZE], ordered=True)

            db.documents.update_one(
                {"_id": document_object_id},
                {"$set": {
                    "gridfs_file_id": gridfs_file_id,
                    "total_pages": len(pages),
                    "total_chunks": len(flat_records),
                    "extracted_characters": sum(len(p["text"]) for p in pages),
                    "status": "completed",
                    "error": None,
                    "ingested_at": time.time(),
                    "updated_at": time.time(),
                }},
            )

            report["documents_processed"] += 1
            report["chunks_indexed"] += len(flat_records)
            report["pages_stored"] += len(page_docs)
            print(
                f"[INGEST] Completed {pdf_path.name}: "
                f"{len(page_docs)} pages, {len(flat_records)} chunks"
            )

        except Exception as exc:
            db.documents.update_one(
                {"_id": document_object_id},
                {"$set": {
                    "status": "failed",
                    "error": f"{type(exc).__name__}: {str(exc)[:500]}",
                    "updated_at": time.time(),
                }},
            )
            raise

    report["chunks_total"] = db.document_chunks.count_documents({})
    report["duration_seconds"] = round(time.perf_counter() - started, 3)
    print(f"[INGEST] Report: {report}")
    return report


def ingest(force: bool = False) -> int:
    """Backward-compatible wrapper returning the number of indexed chunks."""
    return int(ingest_documents(force=force)["chunks_indexed"])


if __name__ == "__main__":
    ingest_documents(force=False)
