# app.py
import uuid
import requests
import streamlit as st

API_URL = "http://localhost:8000/chat"

st.set_page_config(page_title="DocuKnow", page_icon="📓")

st.title("📓 DocuKnow – Google Docs Agent")

# 1. Create or store a session_id in Streamlit session state
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())

st.sidebar.subheader("Session")
st.sidebar.write(f"Session ID: `{st.session_state.session_id}`")

# Optional: allow user to reset session
if st.sidebar.button("Start new session"):
    st.session_state.session_id = str(uuid.uuid4())
    st.session_state.messages = []

# 2. Initialize message history in UI
if "messages" not in st.session_state:
    st.session_state.messages = []

# 3. Render old messages
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# 4. Input box
user_input = st.chat_input("Ask about the files in your Google Docs or tell me what to do...")
if user_input:
    # Show user message
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    # Call backend
    payload = {
        "session_id": st.session_state.session_id,
        "message": user_input,
    }
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            resp = requests.post(API_URL, json=payload)
            if resp.status_code == 200:
                reply = resp.json()["reply"]
            else:
                reply = f"Error from server: {resp.status_code} - {resp.text}"
            st.markdown(reply)

    st.session_state.messages.append({"role": "assistant", "content": reply})
