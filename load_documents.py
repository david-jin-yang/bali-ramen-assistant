import os
import pickle
from pathlib import Path
from openai import OpenAI
from dotenv import load_dotenv
import faiss
import numpy as np

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def get_embedding(text):
    response = client.embeddings.create(
        model="text-embedding-3-small",
        input=text
    )
    return response.data[0].embedding

def chunk_text(text, chunk_size=500, overlap=50):
    words = text.split()
    chunks = []
    start = 0
    while start < len(words):
        end = start + chunk_size
        chunk = " ".join(words[start:end])
        chunks.append(chunk)
        start = end - overlap
    return chunks

def load_all_documents():
    documents_path = Path("./documents")

    all_chunks = []      # the actual text of each chunk
    all_metadata = []    # location, access, source for each chunk
    all_embeddings = []  # the numbers that represent each chunk

    for file_path in documents_path.rglob("*.md"):
        print(f"Loading: {file_path}")

        with open(file_path, "r", encoding="utf-8") as f:
            text = f.read()

        # figure out metadata from the file path
        parts = file_path.parts
        if "chain_wide" in parts:
            location = "chain_wide"
            access = "executive_only"
        elif "location_" in parts[-2]:
            location = parts[-2]
            if "inventory" in file_path.name:
                access = "gm_only"
            else:
                access = "all"
        else:
            location = "unknown"
            access = "all"

        # build a readable context prefix so every chunk knows where it came from
        location_label = location.replace("_", " ").title() if location != "chain_wide" else "Chain-Wide"
        doc_label = file_path.stem.replace("_", " ").title()
        context_prefix = f"[Location: {location_label} | Document: {doc_label}]\n\n"

        chunks = chunk_text(text)
        for chunk in chunks:
            chunk_with_context = context_prefix + chunk
            embedding = get_embedding(chunk_with_context)
            all_chunks.append(chunk_with_context)
            all_metadata.append({
                "location": location,
                "access": access,
                "source": file_path.name
            })
            all_embeddings.append(embedding)

    # save to database folder
    os.makedirs("./database", exist_ok=True)

    # build FAISS index
    embeddings_array = np.array(all_embeddings, dtype="float32")
    index = faiss.IndexFlatL2(embeddings_array.shape[1])
    index.add(embeddings_array)

    faiss.write_index(index, "./database/index.faiss")

    with open("./database/chunks.pkl", "wb") as f:
        pickle.dump(all_chunks, f)

    with open("./database/metadata.pkl", "wb") as f:
        pickle.dump(all_metadata, f)

    print(f"Done! Loaded {len(all_chunks)} chunks into database.")

if __name__ == "__main__":
    load_all_documents()
