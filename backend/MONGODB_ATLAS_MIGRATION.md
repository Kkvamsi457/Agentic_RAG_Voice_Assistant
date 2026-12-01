# Move the existing local MongoDB data to MongoDB Atlas

Changing `MONGODB_URL` changes where the application connects; it does not copy your local database automatically.

## Recommended migration with MongoDB Database Tools

1. Create the Atlas cluster, database user, and Network Access rule.
2. Keep the application stopped while taking the dump to avoid writes during migration.
3. From a terminal where MongoDB Database Tools are installed, dump the local database:

```powershell
mongodump --uri="mongodb://127.0.0.1:27017" --db="atlas_agentic_rag" --out=".\atlas-migration-dump"
```

If audit/logging collections are in a separate local database, dump that database separately:

```powershell
mongodump --uri="mongodb://127.0.0.1:27017" --db="atlas_agentic_rag_logging" --out=".\atlas-migration-dump"
```

4. Restore the dump into Atlas:

```powershell
mongorestore --uri="mongodb+srv://<db_username>:<db_password>@<cluster-host>/?retryWrites=true&w=majority" --nsInclude="atlas_agentic_rag.*" ".\atlas-migration-dump\atlas_agentic_rag"
```

Repeat for the logging database if it is separate. URI-encode special characters in the database password.

5. Set `MONGODB_URL` and `MONGODB_DB` in `backend/.env` to the Atlas connection string and database.
6. Start the backend and verify login, chat history, documents, prompts, audit logs, and error logs.

## Embedding migration

The previous ChromaDB vectors are not automatically transferred by `mongodump`, because they were stored outside MongoDB. The new Atlas implementation writes each vector into `document_chunks.embedding`.

After restoring MongoDB documents, run document ingestion again against Atlas. Existing document records whose chunks do not have an `embedding` field will be reprocessed. Ensure the Atlas Vector Search index is READY before testing RAG search.

Do not delete the old local MongoDB database or ChromaDB folder until the Atlas application has been verified.
