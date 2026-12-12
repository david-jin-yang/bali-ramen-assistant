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

# main app logic
if "user" not in st.session_state:
    show_login()
else:
    show_chat()
