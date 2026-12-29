from app.database.queries import add_chat, get_chat_history

# Insert a sample conversation
add_chat(
    "What is Python?",
    "Python is a high-level programming language."
)

# Retrieve chat history
chats = get_chat_history()

for chat in chats:
    print(dict(chat))