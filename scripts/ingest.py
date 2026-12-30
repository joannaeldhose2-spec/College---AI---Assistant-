from app.database.queries import add_document, delete_document

from io import BytesIO
import hashlib

import chromadb
from pypdf import PdfReader

from app.utils.embeddings import generate_embeddings


# ==========================================
# CHROMADB CONNECTION
# ==========================================

client = chromadb.PersistentClient(path="database")

collection = client.get_or_create_collection(
    name="college_documents"
)


# ==========================================
# SPLIT TEXT INTO CHUNKS
# ==========================================

def split_into_chunks(text, chunk_size=100, overlap=20):

    words = text.split()

    chunks = []

    start = 0

    while start < len(words):

        end = start + chunk_size

        chunk = " ".join(words[start:end])

        chunks.append(chunk)

        if end >= len(words):
            break

        start = end - overlap

    return chunks


# ==========================================
# PROCESS AN UPLOADED PDF
# ==========================================

def add_pdf_to_database(file_name, pdf_bytes):

    # Read PDF
    reader = PdfReader(BytesIO(pdf_bytes))

    # Extract text
    text = ""

    for page in reader.pages:

        page_text = page.extract_text() or ""

        text += page_text + "\n\n"

    if not text.strip():

        raise ValueError(
            "No readable text found in this PDF."
        )

    # Split text into chunks
    chunks = split_into_chunks(text)

    # Generate embeddings
    embeddings = generate_embeddings(chunks)

    # Convert embeddings into Python lists
    embeddings = [
        vector.tolist() if hasattr(vector, "tolist") else list(vector)
        for vector in embeddings
    ]

    # Unique ID based on PDF content
    file_id = hashlib.sha256(pdf_bytes).hexdigest()

    # Generate unique IDs for chunks
    ids = [
        file_id + "_chunk_" + str(i + 1)
        for i in range(len(chunks))
    ]

    # Add source information
    metadatas = []

    for i in range(len(chunks)):

        metadatas.append({
            "source": file_name,
            "file_id": file_id,
            "chunk": i + 1
        })

    # Store chunks in ChromaDB
    collection.upsert(
        ids=ids,
        documents=chunks,
        embeddings=embeddings,
        metadatas=metadatas
    )

    # Store document details in SQLite
    add_document(file_name, file_id)

    return len(chunks)


# ==========================================
# DELETE A PDF AND ITS CHUNKS
# ==========================================

def delete_pdf_from_database(file_id):

    # Get stored chunk IDs and metadata
    stored_data = collection.get(
        include=["metadatas"]
    )

    ids_to_delete = []

    stored_ids = stored_data.get("ids") or []

    stored_metadatas = stored_data.get("metadatas") or []

    for chunk_id, metadata in zip(
        stored_ids,
        stored_metadatas
    ):

        # Match chunks using their unique file ID
        # This also supports older chunks.
        if (
            chunk_id.startswith(file_id + "_chunk_")
            or (
                metadata
                and metadata.get("file_id") == file_id
            )
        ):

            ids_to_delete.append(chunk_id)

    # Delete chunks from ChromaDB
    if ids_to_delete:

        collection.delete(
            ids=ids_to_delete
        )

    # Delete document record from SQLite
    delete_document(file_id)

    return len(ids_to_delete)