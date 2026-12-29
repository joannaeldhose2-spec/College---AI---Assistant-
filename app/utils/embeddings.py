
from chromadb.utils.embedding_functions import DefaultEmbeddingFunction


# Create the embedding function
embedding_function = DefaultEmbeddingFunction()


# Function to convert text into embeddings
def generate_embeddings(texts):

    embeddings = embedding_function(texts)

    return embeddings


# Test with sample sentences
if __name__ == "__main__":

    sample_texts = [
        "A variable stores a value.",
        "A loop repeats instructions."
    ]

    vectors = generate_embeddings(sample_texts)

    print("Number of texts:", len(sample_texts))
    print("Number of embeddings:", len(vectors))
    print("Length of first vector:", len(vectors[0]))
    print("First 5 values:", vectors[0][:5])
