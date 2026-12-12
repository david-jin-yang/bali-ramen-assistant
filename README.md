# Bali Ramen Assistant

A role-based RAG (Retrieval-Augmented Generation) management assistant for Bali Ramen, a fictional 4-location ramen chain.

## Setup

1. Clone the repo
2. Create a virtual environment: `python3 -m venv venv && source venv/bin/activate`
3. Install dependencies: `pip3 install -r requirements.txt`
4. Create a `.env` file with your OpenAI API key:
   ```
   OPENAI_API_KEY=your_key_here
   ```
5. Run the app: `streamlit run app.py`

## Demo Accounts

| Email | Password | Role |
|---|---|---|
| executive@baliramen.com | executive123 | Executive |
| district1@baliramen.com | district123 | District Manager |
| gm@baliramen.com | gm123 | General Manager |
| manager@baliramen.com | manager123 | Manager |
