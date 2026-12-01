# MongoDB Atlas Vector Search setup

This project stores document chunks and embedding arrays in the MongoDB Atlas collection `document_chunks`. ChromaDB is no longer used.

## 1. Configure Atlas

1. Create or select a MongoDB Atlas cluster.
2. Create a database user with read/write access to the application database.
3. Add the development machine's IP address to Atlas Network Access (or configure your approved network access policy).
4. Copy the Atlas application connection string and place it in `backend/.env` as `MONGODB_URL`.
5. Set `MONGODB_DB=atlas_agentic_rag` (or your chosen database name).

## 2. Create the Vector Search index

In Atlas, open the cluster's Search / Vector Search tab, choose database `atlas_agentic_rag`, collection `document_chunks`, create a Vector Search index named `document_chunks_vector_index`, and use this definition:

```json
{
  "fields": [
    {
      "type": "vector",
      "path": "embedding",
      "numDimensions": 384,
      "similarity": "cosine"
    }
  ]
}
```

This must match the configured `VECTOR_INDEX_NAME`, `VECTOR_PATH`, `VECTOR_DIMENSIONS`, and the 384-dimensional `sentence-transformers/all-MiniLM-L6-v2` model. Wait until the index status is READY before querying.

## 3. Ingest documents

Put PDFs in `backend/data`, start the backend, and use the existing authenticated ingestion endpoint or the project's ingestion command. Each chunk document stores its `embedding` array in Atlas. Atlas Vector Search queries the same collection using the `$vectorSearch` aggregation stage.

## 4. Verify

In Atlas Data Explorer or MongoDB Compass connected to the Atlas cluster, open `atlas_agentic_rag.document_chunks`. A chunk should contain `text`, `document_id`, `source_doc`, `page_number`, `embedding_model`, `embedding_dimensions: 384`, and `embedding: [ ... ]`.

Compass is a viewer/client; vector search capability is provided by the Atlas cluster and its Vector Search index. Merely connecting Compass to a local MongoDB server does not enable Atlas Vector Search.

## 5. Important migration note

Existing chunks that were previously indexed only in ChromaDB do not automatically gain Atlas vectors. Back up the existing data, point the application to Atlas, then re-run ingestion so the PDF chunks and vectors are written to Atlas. This project does not automatically copy your local MongoDB or ChromaDB data to Atlas.
