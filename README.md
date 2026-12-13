# Bali Ramen Assistant

A role-based RAG (Retrieval-Augmented Generation) management assistant for Bali Ramen, a fictional 4-location ramen chain. Users log in with a role-specific account and ask natural-language questions about their restaurant's operations, sales, and inventory. Access is restricted by both role level and location.

## Live Demo

https://bali-ramen-assistant.streamlit.app

## Demo Accounts

| Role | Email | Password |
|---|---|---|
| Executive | executive@baliramen.com | executive123 |
| District Manager | district1@baliramen.com | district123 |
| General Manager | gm@baliramen.com | gm123 |
| Manager | manager@baliramen.com | manager123 |

## Setup (Local)

1. Clone the repo
2. Create a virtual environment: `python3 -m venv venv && source venv/bin/activate`
3. Install dependencies: `pip3 install -r requirements.txt`
4. Create a `.env` file with your OpenAI API key:
   ```
   OPENAI_API_KEY=your_key_here
   ```
5. Run the app: `streamlit run app.py`

## Project Structure

- `app.py` — Streamlit UI (login screen, chat interface, sidebar)
- `assistant.py` — RAG pipeline (embedding, FAISS search, role filtering, GPT answer generation)
- `load_documents.py` — One-time ingestion script that chunks documents, generates embeddings, and builds the FAISS index
- `users.py` — Demo user accounts with roles and location access
- `documents/` — Synthetic markdown files (weekly summaries, daily reports, inventory, operations manual)
- `database/` — Pre-built FAISS index and chunk/metadata pickle files (committed so Streamlit Cloud can serve them without re-indexing)
