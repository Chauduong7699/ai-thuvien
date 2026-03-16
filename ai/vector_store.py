from sentence_transformers import SentenceTransformer
import faiss
import numpy as np

model = SentenceTransformer("all-MiniLM-L6-v2")


def create_vector_store(chunks):

    embeddings = model.encode(chunks)

    dimension = embeddings.shape[1]

    index = faiss.IndexFlatL2(dimension)

    index.add(np.array(embeddings))

    return index


def search(query, index, chunks):

    q_embedding = model.encode([query])

    D, I = index.search(q_embedding, 5)

    threshold = 1.2   # ngưỡng độ giống

    results = []

    for dist, idx in zip(D[0], I[0]):
        if dist < threshold:
            results.append(chunks[idx])

    return results