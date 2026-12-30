
import os
import chromadb

from dotenv import load_dotenv
from openai import OpenAI
from app.utils.embeddings import generate_embeddings
import logging

logger = logging.getLogger(__name__)
# Connect to ChromaDB
client = chromadb.PersistentClient(path="database")

collection = client.get_or_create_collection(
    name="college_documents"
)



# STEP 1: Retrieve relevant chunks
def retrieve_chunks(question, n_results=3):

    # Convert question into an embedding
    question_embedding = generate_embeddings([question])[0]

    # Search ChromaDB
    results = collection.query(
        query_embeddings=[question_embedding.tolist()],
        n_results=n_results,
        include=["documents", "metadatas", "distances"]
    )

    return results["documents"][0]


# STEP 2: Generate an answer using Groq
def generate_answer(question, retrieved_chunks):

    # Load environment variables
    load_dotenv()

    # Get Groq API key
    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise ValueError("Groq API key not found in .env")

    # Get model name
    model = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")

    # Connect to Groq
    llm = OpenAI(
        api_key=api_key,
        base_url="https://api.groq.com/openai/v1"
    )

    # Combine retrieved chunks
    context = "\n\n".join(retrieved_chunks)

    # Generate answer
    response = llm.chat.completions.create(
        model=model,

        messages=[
            {
                "role": "system",
                "content": (
                    "You are a helpful college study assistant. "
                    "Answer questions using only the supplied context. "
                    "Explain concepts clearly and simply. "
                    "If the answer is not available in the context, "
                    "clearly say that the uploaded documents do not "
                    "contain enough information."
                )
            },

            {
                "role": "user",
                "content": f"""
                Context:
                {context}

                Question:
                {question}
                """
            }
        ]
    )

    return response.choices[0].message.content


# STEP 3: Test the complete RAG system
if __name__ == "__main__":

    question = "Explain the difference between a stack and a queue."

    logger.info("Searching college documents...")
    chunks = retrieve_chunks(question)

    logger.info("Relevant information retrieved!")

    answer = generate_answer(question, chunks)

    logger.info("Question: %s", question)
    logger.info("AI Answer:")
    logger.info("AI Answer: %s", answer)
