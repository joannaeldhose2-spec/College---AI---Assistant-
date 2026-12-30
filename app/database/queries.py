import uuid
from app.database.connection import get_connection


# ==========================================
# CREATE DATABASE TABLES
# ==========================================

def create_tables():

    connection = get_connection()
    cursor = connection.cursor()

    # Documents table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            file_name TEXT NOT NULL,
            file_id TEXT UNIQUE,
            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Conversations table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS conversations (
            chat_id TEXT PRIMARY KEY,
            title TEXT DEFAULT 'New Chat',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Messages table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chat_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (chat_id)
                REFERENCES conversations(chat_id)
                ON DELETE CASCADE
        )
    """)

    # Old chat history table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question TEXT NOT NULL,
            answer TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Migration tracking table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS migrations (
            migration_name TEXT PRIMARY KEY
        )
    """)

    # Check whether old history has already been migrated
    cursor.execute("""
        SELECT migration_name
        FROM migrations
        WHERE migration_name = 'chat_history_migration'
    """)

    migrated = cursor.fetchone()

    if not migrated:

        cursor.execute("""
            SELECT * FROM chat_history
            ORDER BY id ASC
        """)

        old_chats = cursor.fetchall()

        if old_chats:

            legacy_id = "chat_legacy"

            cursor.execute("""
                INSERT OR IGNORE INTO conversations
                (chat_id, title)
                VALUES (?, ?)
            """, (legacy_id, "Previous Chat History"))

            for chat in old_chats:

                # Save old question
                cursor.execute("""
                    INSERT INTO messages
                    (chat_id, role, content, created_at)
                    VALUES (?, ?, ?, ?)
                """, (
                    legacy_id,
                    "user",
                    chat[1],
                    chat[3]
                ))

                # Save old answer
                cursor.execute("""
                    INSERT INTO messages
                    (chat_id, role, content, created_at)
                    VALUES (?, ?, ?, ?)
                """, (
                    legacy_id,
                    "assistant",
                    chat[2],
                    chat[3]
                ))

        # Mark migration as completed
        cursor.execute("""
            INSERT INTO migrations (migration_name)
            VALUES ('chat_history_migration')
        """)

    connection.commit()
    connection.close()


# ==========================================
# DOCUMENT FUNCTIONS
# ==========================================

def add_document(file_name, file_id):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT OR IGNORE INTO documents
        (file_name, file_id)
        VALUES (?, ?)
    """, (file_name, file_id))

    connection.commit()
    connection.close()


def get_documents():

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT * FROM documents
        ORDER BY uploaded_at DESC
    """)

    documents = cursor.fetchall()

    connection.close()

    return documents


def update_document(file_id, new_name):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        UPDATE documents
        SET file_name = ?
        WHERE file_id = ?
    """, (new_name, file_id))

    connection.commit()
    connection.close()


def delete_document(file_id):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        DELETE FROM documents
        WHERE file_id = ?
    """, (file_id,))

    connection.commit()
    connection.close()


# ==========================================
# CHAT FUNCTIONS
# ==========================================

# Create a new chat session
def create_chat():

    connection = get_connection()
    cursor = connection.cursor()

    chat_id = "chat_" + str(uuid.uuid4())

    cursor.execute("""
        INSERT INTO conversations (chat_id, title)
        VALUES (?, ?)
    """, (chat_id, "New Chat"))

    connection.commit()
    connection.close()

    return chat_id


# Get all chat sessions
def get_chats():

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT chat_id, title, created_at
        FROM conversations
        ORDER BY created_at DESC, rowid DESC
    """)

    chats = cursor.fetchall()

    connection.close()

    return chats


# Get messages belonging to one chat
def get_chat_messages(chat_id):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT role, content, created_at
        FROM messages
        WHERE chat_id = ?
        ORDER BY id ASC
    """, (chat_id,))

    messages = cursor.fetchall()

    connection.close()

    return messages


# Save user question and AI answer
def add_chat(chat_id, question, answer):

    connection = get_connection()
    cursor = connection.cursor()

    # Save user message
    cursor.execute("""
        INSERT INTO messages
        (chat_id, role, content)
        VALUES (?, ?, ?)
    """, (chat_id, "user", question))

    # Save assistant message
    cursor.execute("""
        INSERT INTO messages
        (chat_id, role, content)
        VALUES (?, ?, ?)
    """, (chat_id, "assistant", answer))

    # Generate conversation title
    title = question.strip()[:40] or "New Chat"

    cursor.execute("""
        UPDATE conversations
        SET title = ?
        WHERE chat_id = ? AND title = 'New Chat'
    """, (title, chat_id))

    connection.commit()
    connection.close()


# Clear messages from the selected chat
def clear_chat(chat_id):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        DELETE FROM messages
        WHERE chat_id = ?
    """, (chat_id,))

    # Reset conversation title
    cursor.execute("""
        UPDATE conversations
        SET title = 'New Chat'
        WHERE chat_id = ?
    """, (chat_id,))

    connection.commit()
    connection.close()

    # ==========================================
# DELETE A COMPLETE CHAT
# ==========================================

def delete_chat(chat_id):

    connection = get_connection()
    cursor = connection.cursor()

    # Delete all messages belonging to this chat
    cursor.execute("""
        DELETE FROM messages
        WHERE chat_id = ?
    """, (chat_id,))

    # Delete the conversation itself
    cursor.execute("""
        DELETE FROM conversations
        WHERE chat_id = ?
    """, (chat_id,))

    connection.commit()
    connection.close()


# ==========================================
# DELETE ALL EMPTY CHATS
# ==========================================

def delete_empty_chats():

    connection = get_connection()
    cursor = connection.cursor()

    # Find conversations that have no messages
    cursor.execute("""
        SELECT chat_id
        FROM conversations
        WHERE NOT EXISTS (
            SELECT 1
            FROM messages
            WHERE messages.chat_id = conversations.chat_id
        )
    """)

    empty_chats = [row[0] for row in cursor.fetchall()]

    # Delete those conversations
    cursor.execute("""
        DELETE FROM conversations
        WHERE NOT EXISTS (
            SELECT 1
            FROM messages
            WHERE messages.chat_id = conversations.chat_id
        )
    """)

    connection.commit()
    connection.close()

    return empty_chats