import os
import faiss
import pickle
import numpy as np
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer

load_dotenv()

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
EMBEDDING_DIM = int(os.getenv("EMBEDDING_DIM", "384"))
LOCAL_MODEL_PATH = os.getenv("EMBEDDING_LOCAL_PATH")

os.makedirs("vectorstore", exist_ok=True)

INDEX_PATH = "vectorstore/faiss_index.bin"
METADATA_PATH = "vectorstore/metadata.pkl"

index = None

if os.path.exists(METADATA_PATH):
    with open(METADATA_PATH, "rb") as f:
        texts = pickle.load(f)
else:
    texts = []

if os.path.exists(INDEX_PATH):
    index = faiss.read_index(INDEX_PATH)

embedding_model = None

class DummyEmbeddingModel:
    def __init__(self, dim=EMBEDDING_DIM):
        self.dim = dim

    def encode(self, texts):
        if isinstance(texts, str):
            texts = [texts]
        vectors = []
        for text in texts:
            arr = np.zeros(self.dim, dtype="float32")
            for i, ch in enumerate(text[: self.dim]):
                arr[i] = ord(ch) % 256
            vectors.append(arr)
        return np.array(vectors, dtype="float32")


def get_embedding_model():
    global embedding_model
    if embedding_model is not None:
        return embedding_model

    try:
        if LOCAL_MODEL_PATH:
            embedding_model = SentenceTransformer(LOCAL_MODEL_PATH, local_files_only=True)
        else:
            embedding_model = SentenceTransformer(EMBEDDING_MODEL, local_files_only=True)
    except Exception as exc:
        print(
            "Warning: sentence-transformers model load failed or model is not cached locally. Using dummy embeddings.",
            exc,
        )
        embedding_model = DummyEmbeddingModel()

    return embedding_model


def clear_index():
    global index, texts
    index = None
    texts = []

    if os.path.exists(INDEX_PATH):
        os.remove(INDEX_PATH)

    if os.path.exists(METADATA_PATH):
        os.remove(METADATA_PATH)


def get_all_text() -> str:
    return " ".join(texts)


def store_chunks(chunks):
    global index, texts

    if not chunks:
        return

    model = get_embedding_model()
    embeddings = model.encode(chunks)
    vectors = np.array(embeddings).astype("float32")

    if index is None:
        index = faiss.IndexFlatL2(vectors.shape[1])

    index.add(vectors)

    texts.extend(chunks)

    faiss.write_index(index, INDEX_PATH)

    with open(METADATA_PATH, "wb") as f:
        pickle.dump(texts, f)


def search(query, k=3):
    if len(texts) == 0 or index is None:
        return []

    model = get_embedding_model()
    query_embedding = model.encode(query)
    query_vector = np.array([query_embedding]).astype("float32")

    distances, indices = index.search(query_vector, k)

    results = []

    for i in indices[0]:
        if i < len(texts):
            results.append(texts[i])

    return results