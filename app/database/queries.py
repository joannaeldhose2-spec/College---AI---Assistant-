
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

    # Chat history table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question TEXT NOT NULL,
            answer TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.commit()
    connection.close()


# ==========================================
# DOCUMENT FUNCTIONS
# ==========================================

def add_document(file_name, file_id):

    connection = get_connection()

    connection.execute("""
        INSERT OR IGNORE INTO documents
        (file_name, file_id)
        VALUES (?, ?)
    """, (file_name, file_id))

    connection.commit()
    connection.close()


def get_documents():

    connection = get_connection()

    documents = connection.execute("""
        SELECT * FROM documents
        ORDER BY uploaded_at DESC
    """).fetchall()

    connection.close()

    return documents


def update_document(file_id, new_name):

    connection = get_connection()

    connection.execute("""
        UPDATE documents
        SET file_name = ?
        WHERE file_id = ?
    """, (new_name, file_id))

    connection.commit()
    connection.close()


def delete_document(file_id):

    connection = get_connection()

    connection.execute("""
        DELETE FROM documents
        WHERE file_id = ?
    """, (file_id,))

    connection.commit()
    connection.close()


# ==========================================
# CHAT FUNCTIONS
# ==========================================

def add_chat(question, answer):

    connection = get_connection()

    connection.execute(
        "INSERT INTO chat_history (question, answer) VALUES (?, ?)",
        (question, answer),
    )

    connection.commit()
    connection.close()


def get_chat_history():

    connection = get_connection()

    chats = connection.execute(
        "SELECT * FROM chat_history ORDER BY id DESC"
    ).fetchall()

    connection.close()

    return chats
