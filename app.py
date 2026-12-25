import base64
import glob
import io
import os
import re

import streamlit as st
from google import genai
from google.genai import types
from gtts import gTTS

MODEL = "gemini-3.5-flash-lite"
BASE = "اسمك OSHA AI. رد بالعربي المصري بوضوح، إلا لو المستخدم طلب لغة تانية. "
MODES = {
    "عام": "ساعد في أي سؤال. للصور والفيديو اكتب Prompt بالإنجليزي، لأنك مش بتنشئها.",
    "برمجة": "انت مدرب برمجة: اكتب كود كامل، اشرحه ببساطة، وساعد في حل الأخطاء.",
    "تعليم": "انت مدرس صبور: اشرح خطوة خطوة بأمثلة، واختم بسؤال للتأكد من الفهم.",
    "مقالات": "انت كاتب محترف: عنوان ومقدمة وعناوين فرعية وخاتمة.",
}

DATA = ""
for path in sorted(glob.glob("data_*.txt")):
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        DATA += f"\n\n### {path}\n{f.read()}"
if DATA:
    DATA = ("\nدي معلومات المستخدم. اعتمد عليها في الأسئلة المتعلقة بيها، "
            "ولو الإجابة مش فيها قول كده بوضوح:" + DATA)

st.set_page_config(page_title="OSHA AI", page_icon="🤖")

st.markdown("""
<style>
.me {display:block; margin:0 auto; width:150px; height:150px; border-radius:50%;
     object-fit:cover; border:4px solid #00b4d8; box-shadow:0 0 28px #00b4d8;}
img.me {animation: look 8s ease-in-out infinite;}
@keyframes look {
  0%,100% {transform: perspective(500px) rotateX(0) rotateY(0);}
  25% {transform: perspective(500px) rotateX(25deg) translateY(-10px);}
  50% {transform: perspective(500px) rotateY(30deg);}
  75% {transform: perspective(500px) rotateY(-30deg);}
}
h1 {text-align:center; color:#0096c7;}
@media (prefers-reduced-motion: reduce) {img.me {animation:none;}}
</style>
""", unsafe_allow_html=True)


def encode(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


photo = next((n for n in ["me.jpg", "me.jpeg", "me.png", "me.JPG", "me.PNG"]
              if os.path.exists(n)), None)
if os.path.exists("me.mp4"):
    st.markdown(f'<video class="me" autoplay loop muted playsinline '
                f'src="data:video/mp4;base64,{encode("me.mp4")}"></video>',
                unsafe_allow_html=True)
elif photo:
    kind = "png" if photo.lower().endswith("png") else "jpeg"
    st.markdown(f'<img class="me" src="data:image/{kind};base64,{encode(photo)}">',
                unsafe_allow_html=True)
st.title("OSHA AI")

if "chat" not in st.session_state:
    st.session_state.client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
    st.session_state.chat = st.session_state.client.chats.create(model=MODEL)
    st.session_state.messages = []
    st.session_state.turn = 0

page = st.radio("الطريقة", ["💬 شات", "📞 مكالمة"], horizontal=True,
                label_visibility="collapsed")
mode = st.radio("التخصص", list(MODES), horizontal=True)


def speak(text):
    clean = re.sub(r"```.*?```", " الكود مكتوب على الشاشة. ", text, flags=re.S)
    clean = re.sub(r"[*#`_>|]", "", clean)
    try:
        audio = io.BytesIO()
        gTTS(clean[:1500], lang="ar").write_to_fp(audio)
        return audio.getvalue()
    except Exception:
        st.warning("الصوت مش متاح دلوقتي، الرد مكتوب قدامك.")
        return None


def ask(parts, extra=""):
    config = types.GenerateContentConfig(system_instruction=BASE + MODES[mode] + extra + DATA)
    try:
        return st.session_state.chat.send_message(parts, config=config).text
    except Exception as e:
        st.error(f"الرسالة ماوصلتش ({type(e).__name__}). استنى دقيقة وجرب تاني.")
        return None


def show(role, text):
    st.chat_message(role, avatar=photo if role == "assistant" else None).markdown(text)


for role, text in st.session_state.messages:
    show(role, text)

if page == "💬 شات":
    voice = st.toggle("اقرأ الرد بصوت")
    msg = st.chat_input("اكتب، ارفع ملف، أو سجل صوتك", accept_file="multiple",
                        file_type=["png", "jpg", "jpeg", "pdf", "txt", "py"],
                        accept_audio=True)
    if msg:
        text = msg.text or ""
        parts, names = [], []
        for f in msg.files:
            name = f.name.lower()
            mime = ("application/pdf" if name.endswith("pdf") else
                    "text/plain" if name.endswith(("txt", "py")) else
                    "image/png" if name.endswith("png") else "image/jpeg")
            parts.append(types.Part.from_bytes(data=f.getvalue(), mime_type=mime))
            names.append(f.name)
        if msg.audio:
            parts.append(types.Part.from_bytes(data=msg.audio.getvalue(),
                                               mime_type="audio/wav"))
            names.append("رسالة صوتية")
        parts.append(text or "افهم المرفق ورد عليه.")
        label = " ".join([text] + [f"📎 {n}" for n in names])
        show("user", label)
        answer = ask(parts)
        if answer:
            show("assistant", answer)
            st.session_state.messages += [("user", label), ("assistant", answer)]
            if voice and (sound := speak(answer)):
                st.audio(sound, format="audio/mp3", autoplay=True)
else:
    st.info("دوس على الميكروفون واتكلم، ولما تخلص دوس إيقاف. هرد عليك بالصوت.")
    record = st.audio_input("اتكلم", key=f"call{st.session_state.turn}")
    if record:
        with st.spinner("بسمعك..."):
            answer = ask(
                [types.Part.from_bytes(data=record.getvalue(), mime_type="audio/wav")],
                " دي مكالمة صوتية: رد في جملتين أو تلاتة بكلام طبيعي من غير رموز.")
        if answer:
            st.session_state.messages += [("user", "🎤 كلامك"), ("assistant", answer)]
            st.session_state.reply = speak(answer)
            st.session_state.turn += 1
            st.rerun()
    if st.session_state.get("reply"):
        st.audio(st.session_state.reply, format="audio/mp3", autoplay=True)
