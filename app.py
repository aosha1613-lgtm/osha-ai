import streamlit as st
from google import genai
from google.genai import types

st.title("OSHA AI 🤖")

if "chat" not in st.session_state:
    st.session_state.client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
    st.session_state.chat = st.session_state.client.chats.create(
        model="gemini-3.5-flash-lite",
        config=types.GenerateContentConfig(
            system_instruction="اسمك OSHA AI. رد بالعربي المصري باختصار ووضوح."
        ),
    )
    st.session_state.messages = []

for role, text in st.session_state.messages:
    st.chat_message(role).write(text)

question = st.chat_input("اكتب سؤالك...")
if question:
    st.chat_message("user").write(question)
    try:
        answer = st.session_state.chat.send_message(question).text
        st.chat_message("assistant").write(answer)
        st.session_state.messages += [("user", question), ("assistant", answer)]
    except Exception:
        st.error("حصلت مشكلة، استنى شوية وجرب تاني.")
