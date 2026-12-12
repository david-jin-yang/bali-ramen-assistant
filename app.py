import streamlit as st
from assistant import get_answer
from users import USERS

st.set_page_config(page_title="Bali Ramen Assistant", page_icon="🍜", layout="centered")

def show_login():
    st.title("Bali Ramen Assistant")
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

    # chat input
    if prompt := st.chat_input("Ask a question about your restaurant..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Searching documents..."):
                answer = get_answer(prompt, user)
            st.markdown(answer)

        st.session_state.messages.append({"role": "assistant", "content": answer})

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
        st.markdown("### 💡 Example Questions")

        role_questions = {
            "executive": [
                "What is the highest performing store?",
                "What are the net sales for Downtown in 2026?",
                "What are our standard operating procedures?",
                "What is the chain-wide food cost target?",
                "How is Westside performing compared to last year?",
            ],
            "district": [
                "What were last week's sales at Downtown?",
                "What is the current inventory status at Westside?",
                "Are there any staffing issues at my locations?",
                "What is the food cost percentage this month?",
                "What are the top selling menu items?",
            ],
            "gm": [
                "What is this week's labor cost?",
                "What inventory do I need to order?",
                "What are my store's sales this month?",
                "What is the current food cost percentage?",
                "What are the opening and closing procedures?",
            ],
            "manager": [
                "What are the opening procedures?",
                "How do I handle a customer complaint?",
                "What is the standard portion size for tonkotsu?",
                "What are the food safety requirements?",
                "What is the daily checklist?",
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
