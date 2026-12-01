"""MongoDB Atlas connection and collection accessors."""
from pymongo import MongoClient
from .config import MONGO_URL, MONGO_DB

if not MONGO_URL:
    raise RuntimeError("Set MONGODB_URL to your MongoDB Atlas connection string in backend/.env.")

client = MongoClient(MONGO_URL, serverSelectionTimeoutMS=10000, retryWrites=True, w="majority", appname="AtlasAgenticRAG")
db = client[MONGO_DB]
users = db["users"]
roles = db["roles"]
permissions = db["permissions"]
prompts = db["prompts"]
documents = db["documents"]
document_pages = db["document_pages"]
document_chunks = db["document_chunks"]
chat_history = db["chat_history"]
