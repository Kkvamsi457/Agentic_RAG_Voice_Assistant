"""Document ingestion and status service facade."""
from ..rag.ingestion import ingest_documents, ingest, extract_pdf, extract_pdf_pages
__all__ = ["ingest_documents", "ingest", "extract_pdf", "extract_pdf_pages"]
