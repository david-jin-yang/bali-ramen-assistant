import os
import pickle
import numpy as np
import faiss
from openai import OpenAI, AuthenticationError, RateLimitError, APITimeoutError, APIError
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


class RAGPipeline:
    """Handles document retrieval and answer generation for the Bali Ramen Assistant.

    Loads a pre-built FAISS index and uses OpenAI embeddings to find relevant
    document chunks, then passes them to GPT to generate a grounded answer.
    """

    def __init__(self, db_dir: str, api_key: str):
        """Initialize the pipeline by loading the FAISS index and document chunks.

        Args:
            db_dir: Path to the directory containing index.faiss, chunks.pkl, metadata.pkl.
            api_key: OpenAI API key.
        """
        self.client = OpenAI(api_key=api_key)
        self.index = faiss.read_index(os.path.join(db_dir, "index.faiss"))

        with open(os.path.join(db_dir, "chunks.pkl"), "rb") as f:
            self.chunks = pickle.load(f)

        with open(os.path.join(db_dir, "metadata.pkl"), "rb") as f:
            self.metadata = pickle.load(f)

    def _embed(self, text: str) -> np.ndarray:
        """Convert text to a float32 embedding vector using OpenAI.

        Args:
            text: The text to embed.

        Returns:
            A (1, D) float32 numpy array.

        Raises:
            RuntimeError: On any OpenAI API failure.
        """
        try:
            response = self.client.embeddings.create(
                model="text-embedding-3-small",
                input=text
            )
        except AuthenticationError:
            raise RuntimeError("Invalid OpenAI API key. Please check your configuration.")
        except RateLimitError:
            raise RuntimeError("OpenAI rate limit reached. Please wait a moment and try again.")
        except APITimeoutError:
            raise RuntimeError("Request timed out. Please try again.")
        except APIError as e:
            raise RuntimeError(f"OpenAI API error: {e}")

        return np.array([response.data[0].embedding], dtype="float32")

    def search(self, query: str, user: dict, top_k: int = 20):
        """Find the most relevant chunks for a query, filtered by user access.

        Args:
            query: The user's natural-language question.
            user: Dict with keys 'access' (list) and 'locations' (list).
            top_k: Maximum number of chunks to return.

        Returns:
            Tuple of (list of chunk texts, list of source metadata dicts).
        """
        query_embedding = self._embed(query)

        # search all chunks by L2 distance
        _, indices = self.index.search(query_embedding, len(self.chunks))

        results = []
        sources = []
        seen_sources = set()

        for i in indices[0]:
            if i == -1:
                continue
            chunk_meta = self.metadata[i]

            # enforce role-based access control
            if chunk_meta["access"] in user["access"]:
                if (user["locations"] == ["all"]
                        or chunk_meta["location"] == "chain_wide"
                        or chunk_meta["location"] in user["locations"]):
                    results.append(self.chunks[i])
                    source_key = (chunk_meta["location"], chunk_meta["source"])
                    if source_key not in seen_sources:
                        seen_sources.add(source_key)
                        sources.append(chunk_meta)

            if len(results) >= top_k:
                break

        return results, sources

    def get_answer(self, query: str, user: dict):
        """Generate a grounded answer to the user's query using retrieved context.

        Args:
            query: The user's natural-language question.
            user: Dict with keys 'name', 'role', 'locations', 'access'.

        Returns:
            Tuple of (answer string, list of source metadata dicts).
        """
        results, sources = self.search(query, user)

        if not results:
            return "I don't have that information in the available documents.", []

        context = "\n\n---\n\n".join(results)
        role_description = f"Role: {user['role'].upper()} | Name: {user['name']} | Location access: {', '.join(user['locations'])}"

        prompt = f"""You are a Bali Ramen management assistant.
{role_description}

Answer using ONLY the context provided below. If the answer is not in the context, say: "I don't have that information in the available documents." Do not speculate or use outside knowledge.

Context:
{context}

Question: {query}

Answer:"""

        try:
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.2
            )
        except AuthenticationError:
            return "Authentication error: Invalid API key.", []
        except RateLimitError:
            return "Rate limit reached. Please wait a moment and try again.", []
        except APITimeoutError:
            return "Request timed out. Please try again.", []
        except APIError as e:
            return f"An API error occurred: {e}", []

        return response.choices[0].message.content, sources


# module-level instance used by app.py
_pipeline = RAGPipeline(
    db_dir=os.path.join(BASE_DIR, "database"),
    api_key=os.getenv("OPENAI_API_KEY")
)


def get_answer(query: str, user: dict):
    """Module-level convenience wrapper around RAGPipeline.get_answer."""
    return _pipeline.get_answer(query, user)
