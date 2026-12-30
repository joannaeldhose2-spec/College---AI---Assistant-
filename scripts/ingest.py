
from app.database.queries import add_document
from io import BytesIO
import hashlib

import chromadb
from pypdf import PdfReader
from app.utils.embeddings import generate_embeddings

# Connect to the existing database
client = chromadb.PersistentClient(path="database")

collection = client.get_or_create_collection(
    name="college_documents"
)


# Split text into smaller chunks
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


# Process an uploaded PDF
def add_pdf_to_database(file_name, pdf_bytes):

    # Read PDF from uploaded bytes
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

    # Split into chunks
    chunks = split_into_chunks(text)

    # Generate embeddings
    embeddings = generate_embeddings(chunks)

    # Convert embeddings into Python lists
    embeddings = [
        vector.tolist() if hasattr(vector, "tolist") else list(vector)
        for vector in embeddings
    ]

    # Create a unique ID based on PDF content
    file_id = hashlib.sha256(pdf_bytes).hexdigest()

    ids = [
        file_id + "_chunk_" + str(i + 1)
        for i in range(len(chunks))
    ]

    # Add source information
    metadatas = []

    for i in range(len(chunks)):
        metadatas.append({
            "source": file_name,
            "chunk": i + 1
        })

    # Store in ChromaDB
        
    collection.upsert(
        ids=ids,
        documents=chunks,
        embeddings=embeddings,
        metadatas=metadatas
    )

    # Store document details in SQLite
    add_document(file_name, file_id)

    return len(chunks)