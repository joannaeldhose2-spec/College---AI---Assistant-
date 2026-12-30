
# 🎓 College AI Assistant

An AI-powered college study assistant built using Python, Retrieval-Augmented Generation (RAG), ChromaDB and Groq.

## Features

- Upload multiple college PDF documents.
- Extract and process PDF text.
- Split documents into smaller chunks.
- Generate text embeddings.
- Store and retrieve information using ChromaDB.
- Ask questions and receive AI-generated answers.
- Chat interface built using Streamlit.

## Tech Stack

- Python
- Streamlit
- Groq API
- ChromaDB
- PyPDF
- Embeddings

## Project Structure

```text
College-AI-Assistant/
├── app.py
├── ingest.py
├── rag.py
├── embeddings.py
├── requirements.txt
├── documents/
├── database/
└── .streamlit/
    └── config.toml
```

## Setup

1. Clone the repository.
2. Create a virtual environment:

   python3 -m venv venv

3. Activate it:

   source venv/bin/activate

4. Install dependencies:

   pip install -r requirements.txt

5. Create a `.env` file and add your Groq API credentials:

   GROQ_API_KEY=your_api_key

   GROQ_MODEL=openai/gpt-oss-20b

6. Initialize the database:

   python init_db.py

7. Run the application:

   python -m streamlit run app/main.py

## Security

Never commit your `.env` file or API keys to GitHub.
