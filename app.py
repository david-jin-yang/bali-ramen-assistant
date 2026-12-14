import streamlit as st
import pickle
import os
from assistant import get_answer
from users import USERS

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def get_loaded_documents(user=None):
    with open(os.path.join(BASE_DIR, "database", "metadata.pkl"), "rb") as f:
        metadata = pickle.load(f)
    # group unique sources by location, filtered by user access if provided
    docs = {}
    total = 0
    for m in metadata:
        if user:
            if m["access"] not in user["access"]:
                continue
            if user["locations"] != ["all"] and m["location"] != "chain_wide" and m["location"] not in user["locations"]:
                continue
        loc = m["location"].replace("_", " ").title()
        src = m["source"]
        if loc not in docs:
            docs[loc] = {}
        if src not in docs[loc]:
            docs[loc][src] = m["location"]
        total += 1
    return docs, total

def get_doc_preview(location: str, source: str) -> str:
    """Return the first 300 characters of a document file as a preview."""
    if location == "chain_wide":
        path = os.path.join(BASE_DIR, "documents", "chain_wide", source)
    else:
        path = os.path.join(BASE_DIR, "documents", "locations", location, source)
    try:
        with open(path, "r", encoding="utf-8") as f:
            content = f.read(600).strip()
        return content[:300] + "..." if len(content) >= 300 else content
    except FileNotFoundError:
        return "Preview unavailable."

st.set_page_config(page_title="Bali Ramen Assistant", page_icon="🍜", layout="centered")

def show_login():
    st.title("🍜 Bali Ramen Assistant")
    st.markdown("""
A role-based management assistant for **Bali Ramen**, a 4-location ramen chain.
Ask natural-language questions about sales, operations, inventory, and more.
Access is restricted by your role and location — managers see only what's relevant to them.
    """)
    st.divider()
    st.subheader("Please sign in")

    email = st.text_input("Email")
    password = st.text_input("Password", type="password")

    if st.button("Sign In"):
        if email in USERS and USERS[email]["password"] == password:
            st.session_state.user = USERS[email]
            st.session_state.user["email"] = email
            st.session_state.messages = []
            st.rerun()
        else:
            st.error("Invalid email or password.")

    with st.expander("Demo Accounts"):
        st.markdown("""
| Role | Email | Password |
|---|---|---|
| Executive | executive@baliramen.com | executive123 |
| District Manager | district1@baliramen.com | district123 |
| General Manager | gm@baliramen.com | gm123 |
| Manager | manager@baliramen.com | manager123 |
        """)

def show_chat():
    user = st.session_state.user

    # role badge in header
    role_labels = {
        "executive": "Executive · All Locations",
        "district": f"District Manager · {', '.join(user['locations'][:2])}{'...' if len(user['locations']) > 2 else ''}",
        "gm": f"GM · {user['locations'][0].replace('location_0', 'Location ').replace('_', ' ').title()}",
        "manager": f"Manager · {user['locations'][0].replace('location_0', 'Location ').replace('_', ' ').title()}"
    }

    st.title("🍜 Bali Ramen Assistant")
    st.markdown(f"**{user['name']}** &nbsp;|&nbsp; `{role_labels.get(user['role'], user['role'])}`")
    st.divider()

    # chat history
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if message["role"] == "assistant" and message.get("sources"):
                with st.expander("Sources"):
                    for s in message["sources"]:
                        loc = s["location"].replace("_", " ").title()
                        st.caption(f"📄 {s['source']} — {loc}")

    # chat input
    if prompt := st.chat_input("Ask a question about your restaurant..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Searching documents..."):
                answer, sources = get_answer(prompt, user)
            st.markdown(answer)
            if sources:
                with st.expander("Sources"):
                    for s in sources:
                        loc = s["location"].replace("_", " ").title()
                        st.caption(f"📄 {s['source']} — {loc}")

        st.session_state.messages.append({"role": "assistant", "content": answer, "sources": sources})

    # sign out in sidebar
    with st.sidebar:
        st.markdown(f"### Signed in as")
        st.markdown(f"**{user['name']}**")
        st.markdown(f"`{user['role'].upper()}`")
        st.divider()
        if st.button("Sign Out"):
            st.session_state.clear()
            st.rerun()

        st.divider()
        st.markdown("### 📂 Loaded Documents")
        docs, total_chunks = get_loaded_documents(user)
        st.caption(f"{total_chunks} chunks indexed")
        for location, sources in sorted(docs.items()):
            st.markdown(f"**{location}**")
            for src, raw_location in sorted(sources.items()):
                with st.expander(src):
                    preview = get_doc_preview(raw_location, src)
                    st.caption(preview)

        st.divider()
        st.markdown("### 💡 Example Questions")

        role_questions = {
            "executive": [
                "What were Downtown's daily sales on August 4, 2026?",
                "What were Northgate's daily sales on November 3, 2026?",
                "What was Westside's labor cost percentage in January 2025?",
                "What locations does Bali Ramen operate?",
                "What is the chain-wide food cost target?",
            ],
            "district": [
                "What were Downtown's daily sales on August 4, 2026?",
                "What was Westside's labor cost percentage in January 2025?",
                "What inventory does Downtown need to order this week?",
                "What was the top day of the week at Downtown in early August 2026?",
                "What are the overtime hours for Westside in January 2025?",
            ],
            "gm": [
                "What were our daily sales on August 4, 2026?",
                "What was our labor cost percentage in January 2025?",
                "What inventory do we need to order this week?",
                "What is the bowls per labor hour target?",
                "What is the chain-wide food cost target?",
            ],
            "manager": [
                "What is the opening procedure?",
                "What are the food safety standards?",
                "What is the dress code policy?",
                "Who are the founders of Bali Ramen?",
                "What is the mission statement?",
            ],
        }

        questions = role_questions.get(user["role"], [])
        for q in questions:
            st.markdown(f"- {q}")

# main app logic
if "user" not in st.session_state:
    show_login()
else:
    show_chat()
