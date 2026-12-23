import base64
import os
import streamlit as st
from google import genai
from google.genai import types

names = ["me.jpg", "me.jpeg", "me.png", "me.JPG", "me.PNG"]
photo = next((n for n in names if os.path.exists(n)), None)

if photo:
    with open(photo, "rb") as f:
        img = base64.b64encode(f.read()).decode()
    kind = "png" if photo.lower().endswith("png") else "jpeg"
    st.markdown(f"""
    <style>
    .me {{display:block; margin:30px auto; width:170px; height:170px;
          border-radius:50%; object-fit:cover; border:4px solid #00b4d8;
          box-shadow:0 0 30px #00b4d8;
          animation: look 8s ease-in-out infinite;}}
    @keyframes look {{
      0%, 100% {{transform: perspective(500px) translate(0,0) rotateX(0deg) rotateY(0deg);}}
      20% {{transform: perspective(500px) translate(0,-15px) rotateX(30deg) rotateY(0deg);}}
      40% {{transform: perspective(500px) translate(0,15px) rotateX(-30deg) rotateY(0deg);}}
      60% {{transform: perspective(500px) translate(15px,0) rotateX(0deg) rotateY(35deg);}}
      80% {{transform: perspective(500px) translate(-15px,0) rotateX(0deg) rotateY(-35deg);}}
    }}
    </style>    <img class="me" src="data:image/{kind};base64,{img}">
    """, unsafe_allow_html=True)

st.title("OSHA AI 🤖")

if "chat" not in st.session_state:
    st.session_state.client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
    st.session_state.chat = st.session_state.client.chats.create(
        model="gemini-3.5-flash-lite",
        config=types.GenerateContentConfig(
            system_instruction="""اسمك OSHA AI. رد بالعربي المصري بوضوح.
تخصصك:
1. البرمجة: اكتب كود كامل واشرحه ببساطة وساعد في حل الأخطاء.
2. التعليم: اشرح خطوة خطوة بأمثلة، واختم بسؤال للتأكد من الفهم.
3. المقالات: اكتب بعنوان ومقدمة وعناوين فرعية وخاتمة.
4. الصور والفيديو: انت مش بتنشئها بنفسك، لكن اكتب Prompt احترافي بالإنجليزي، ووجّه المستخدم لتطبيق Gemini للصور وGoogle Flow للفيديو."""
        ),
    )
    st.session_state.messages = []

for role, text in st.session_state.messages:
    st.chat_message(role, avatar=photo if role == "assistant" else None).write(text)

question = st.chat_input("اكتب سؤالك...")
if question:
    st.chat_message("user").write(question)
    try:
        answer = st.session_state.chat.send_message(question).text
        st.chat_message("assistant", avatar=photo).write(answer)
        st.session_state.messages += [("user", question), ("assistant", answer)]
    except Exception:
        st.error("حصلت مشكلة، استنى شوية وجرب تاني.")
