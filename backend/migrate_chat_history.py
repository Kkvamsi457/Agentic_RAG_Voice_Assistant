"""One-time migration from chat_sessions + chat_messages to chat_history.

Run from the backend directory after configuring the same .env used by the API:
    python migrate_chat_history.py

This script copies data and does NOT delete the old collections. Verify the
new chat_history collection in MongoDB Compass before manually removing any
legacy collections.
"""

from app import auth
from app.chat_service import chat_history, initialize_chat_storage

old_sessions = auth.db["chat_sessions"]
old_messages = auth.db["chat_messages"]

initialize_chat_storage()

migrated = 0
skipped = 0

for session in old_sessions.find({}):
    session_id = str(session["_id"])

    # Never overwrite a session already present in the new collection.
    if chat_history.find_one({"_id": session["_id"]}):
        skipped += 1
        print(f"Skipped existing session: {session_id}")
        continue

    messages = list(
        old_messages.find({
            "session_id": session["_id"],
            "user_id": session.get("user_id"),
        }).sort([("created_at", 1), ("_id", 1)])
    )

    embedded = []
    for message in messages:
        embedded.append({
            "message_id": message["_id"],
            "role": message.get("role", "user"),
            "content": message.get("content", ""),
            "tool": message.get("tool"),
            "tool_label": message.get("tool_label"),
            "citations": message.get("citations", []),
            "steps": message.get("steps", []),
            "created_at": message.get("created_at"),
        })

    new_doc = {
        "_id": session["_id"],
        "session_id": session_id,
        "user_id": session.get("user_id"),
        "username": session.get("username"),
        "user_role": session.get("user_role"),
        "title": session.get("title", "New chat"),
        "messages": embedded,
        "created_at": session.get("created_at"),
        "updated_at": session.get("updated_at"),
        "last_message_at": session.get("last_message_at"),
        "message_count": len(embedded),
        "is_deleted": session.get("is_deleted", False),
    }

    chat_history.insert_one(new_doc)
    migrated += 1
    print(f"Migrated session {session_id}: {len(embedded)} messages")

print("\nMigration finished.")
print(f"Migrated: {migrated}")
print(f"Skipped: {skipped}")
print(f"New chat_history documents: {chat_history.count_documents({})}")
print("Legacy collections were NOT deleted. Verify the new data first.")
