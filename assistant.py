import os
import pickle
import numpy as np
import faiss
from openai import OpenAI, AuthenticationError, RateLimitError, APITimeoutError, APIError
from dotenv import load_dotenv

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# use absolute paths so this works from any working directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_DIR = os.path.join(BASE_DIR, "database")

# load the database that load_documents.py built
index = faiss.read_index(os.path.join(DB_DIR, "index.faiss"))

with open(os.path.join(DB_DIR, "chunks.pkl"), "rb") as f:
    chunks = pickle.load(f)

with open(os.path.join(DB_DIR, "metadata.pkl"), "rb") as f:
    metadata = pickle.load(f)

def search(query, user, top_k=5):
      # embed the question
      try:
          response = client.embeddings.create(
              model="text-embedding-3-small",
              input=query
          )
      except AuthenticationError:
          raise RuntimeError("Invalid OpenAI API key. Please check your configuration.")
      except RateLimitError:
          raise RuntimeError("OpenAI rate limit reached. Please wait a moment and try again.")
      except APITimeoutError:
          raise RuntimeError("Request timed out. Please try again.")
      except APIError as e:
          raise RuntimeError(f"OpenAI API error: {e}")
      query_embedding = np.array([response.data[0].embedding], dtype="float32")

      # search all chunks (only 135 total, so this is fast and reliable)
      distances, indices = index.search(query_embedding, len(chunks))

      # filter results based on user's role and location
      results = []
      for i in indices[0]:
          if i == -1:
              continue
          chunk_meta = metadata[i]
          if chunk_meta["access"] in user["access"]:
              if user["locations"] == ["all"] or chunk_meta["location"] == "chain_wide" or chunk_meta["location"] in user["locations"]:
                  results.append(chunks[i])
          if len(results) >= top_k:
              break

      return results

def get_answer(query, user):
      results = search(query, user, top_k=20)

      if not results:
          return "I don't have that information in the available documents."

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
          response = client.chat.completions.create(
              model="gpt-4o-mini",
              messages=[{"role": "user", "content": prompt}],
              temperature=0.2
          )
      except AuthenticationError:
          return "Authentication error: Invalid API key."
      except RateLimitError:
          return "Rate limit reached. Please wait a moment and try again."
      except APITimeoutError:
          return "Request timed out. Please try again."
      except APIError as e:
          return f"An API error occurred: {e}"

      return response.choices[0].message.content
