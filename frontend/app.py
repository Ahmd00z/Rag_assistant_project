import html

import streamlit as st

from api_client import API_BASE_URL, APIError, ask

st.set_page_config(
    page_title="مساعد كتاب الحملة الفرنسية",
    page_icon="📖",
    layout="centered",
    initial_sidebar_state="expanded",
)

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Amiri:wght@400;700&family=IBM+Plex+Sans+Arabic:wght@400;500;600&display=swap');

:root {
  --ink: #16233B;
  --paper: #F3F5F8;
  --card: #FFFFFF;
  --line: #DDE3EC;
  --lapis: #2B5C8F;
  --muted: #5B6B82;
  --brass-ink: #7A5A14;
  --brass-bg: #F6EFDD;
}

html, body, .stApp {
  background: var(--paper);
  color: var(--ink);
  font-family: 'IBM Plex Sans Arabic', 'Segoe UI', Tahoma, sans-serif;
}

#MainMenu, footer, [data-testid="stDeployButton"] { visibility: hidden; }
header[data-testid="stHeader"] { background: transparent; }

.block-container {
  max-width: 780px;
  padding-top: 2.5rem;
  padding-bottom: 6rem;
  direction: rtl;
}

/* ---------- Title ---------- */
.hero-title {
  font-family: 'Amiri', 'Times New Roman', serif;
  font-size: 2.4rem;
  font-weight: 700;
  line-height: 1.5;
  color: var(--ink);
  margin: 0;
}
.hero-sub {
  color: var(--muted);
  font-size: 1.05rem;
  line-height: 1.9;
  margin: .3rem 0 1.8rem;
}
.hint {
  color: var(--muted);
  font-size: .98rem;
  margin: 0 0 .7rem;
}

/* ---------- Sidebar ---------- */
[data-testid="stSidebar"] {
  background: var(--card);
  border-right: 1px solid var(--line);
}
[data-testid="stSidebarContent"] { direction: rtl; text-align: right; }
.side-title {
  font-family: 'Amiri', serif;
  font-size: 1.35rem;
  font-weight: 700;
  line-height: 1.7;
  margin-bottom: .4rem;
}
.side-text {
  color: var(--muted);
  font-size: .95rem;
  line-height: 1.9;
  margin-bottom: 1.4rem;
}
.side-label {
  font-weight: 600;
  font-size: .95rem;
  margin-bottom: .3rem;
}
.chapters { list-style: none; margin: 0 0 1.5rem; padding: 0; }
.chapters li {
  display: flex;
  justify-content: space-between;
  gap: .8rem;
  padding: .5rem 0;
  border-bottom: 1px solid var(--line);
  font-size: .95rem;
}
.chapters li span:last-child { color: var(--muted); white-space: nowrap; }

/* ---------- Chat messages ---------- */
[data-testid="stChatMessage"] {
  direction: rtl;
  background: var(--card);
  border: 1px solid var(--line);
  border-radius: 14px;
  padding: 1rem 1.2rem;
  margin-bottom: .9rem;
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
  background: #EAF0F7;
  border-color: #D3DEEB;
}
[data-testid="stChatMessage"] p { font-size: 1.05rem; line-height: 2; }

.answer {
  font-family: 'Amiri', 'Times New Roman', serif;
  font-size: 1.25rem;
  line-height: 2.1;
  color: var(--ink);
}
.cite {
  display: inline-block;
  margin-top: .9rem;
  padding: .25rem .85rem;
  background: var(--brass-bg);
  color: var(--brass-ink);
  border-radius: 999px;
  font-size: .9rem;
  font-weight: 500;
}

[data-testid="stExpander"] {
  border: 1px solid var(--line);
  border-radius: 10px;
  background: transparent;
  margin-top: .8rem;
}
[data-testid="stExpander"] summary { direction: rtl; font-size: .95rem; color: var(--muted); }
[data-testid="stAlert"] { direction: rtl; border-radius: 12px; }

/* ---------- Buttons (example questions, new chat) ---------- */
.stButton > button {
  width: 100%;
  justify-content: flex-start;
  direction: rtl;
  background: var(--card);
  border: 1px solid var(--line);
  border-radius: 12px;
  padding: .75rem 1rem;
  color: var(--ink);
  font-family: inherit;
  font-size: 1rem;
  line-height: 1.7;
}
.stButton > button p { text-align: right; }
.stButton > button:hover { border-color: var(--lapis); color: var(--lapis); }
.stButton > button:focus-visible { outline: 2px solid var(--lapis); outline-offset: 2px; }

/* ---------- Chat input ---------- */
[data-testid="stChatInput"] {
  border: 1px solid var(--line);
  border-radius: 14px;
  background: var(--card);
}
[data-testid="stChatInput"]:focus-within {
  border-color: var(--lapis);
  box-shadow: 0 0 0 3px rgba(43, 92, 143, .15);
}
[data-testid="stChatInput"] textarea {
  direction: rtl;
  text-align: right;
  font-family: inherit;
  font-size: 1.05rem;
}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

if not API_BASE_URL:
    st.error("المتغير API_BASE_URL غير مضبوط. أنشئ ملف frontend/.env وأضف: API_BASE_URL=http://localhost:8000")
    st.stop()

EXAMPLE_QUESTIONS = [
    "ما هي دوافع فرنسا لغزو مصر واحتلالها؟",
    "من هو الجنرال جاك منو وكيف تدرج في مناصبه العسكرية؟",
    "كيف جرت مفاوضات خروج الفرنسيين من مصر ومعاهدة العريش؟",
    "ما هي أبرز آثار التجربة الاستعمارية الفرنسية على مصر؟",
]

# (section name, first page) - from the book's table of contents
SECTIONS = [
    ("سيرة منو", 7),
    ("فرنسا والشرق", 29),
    ("غزو مصر", 91),
    ("التجربة الاستعمارية", 235),
    ("خروج الفرنسيين", 345),
    ("أثر التجربة الاستعمارية", 559),
    ("نهاية منو", 693),
]

if "messages" not in st.session_state:
    st.session_state.messages = []
if "pending" not in st.session_state:
    st.session_state.pending = None


def set_pending(question: str) -> None:
    st.session_state.pending = question


def reset_chat() -> None:
    st.session_state.messages = []
    st.session_state.pending = None


def split_citation(answer: str) -> tuple[str, str]:
    """Separate the answer body from the trailing 'المصدر: ...' line added by the backend."""
    body, sep, citation = answer.rpartition("\n\nالمصدر:")
    if not sep:
        return answer.strip(), ""
    return body.strip(), citation.strip()


def to_html(text: str) -> str:
    return html.escape(text).replace("\n", "<br>")


def render_answer(answer: str, sources: list[str]) -> None:
    body, citation = split_citation(answer)
    st.markdown(f'<div class="answer">{to_html(body)}</div>', unsafe_allow_html=True)
    if citation:
        st.markdown(f'<span class="cite">المصدر: {html.escape(citation)}</span>', unsafe_allow_html=True)
    if sources:
        with st.expander(f"المقاطع المسترجعة ({len(sources)})"):
            for source in sources:
                st.markdown(f"- {source}")


# ---------- Sidebar ----------
with st.sidebar:
    st.markdown('<div class="side-title">الحملة الفرنسية وخروج الفرنسيين من مصر</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="side-text">تُستخرج الإجابات من نص الكتاب فقط، ويظهر مع كل إجابة الفصل والصفحة التي اعتمدت عليها.</div>',
        unsafe_allow_html=True,
    )
    items = "".join(f"<li><span>{name}</span><span>صـ {page}</span></li>" for name, page in SECTIONS)
    st.markdown(
        f'<div class="side-label">أقسام الكتاب</div><ul class="chapters">{items}</ul>',
        unsafe_allow_html=True,
    )
    st.button("محادثة جديدة", on_click=reset_chat, key="new_chat")

# ---------- Header ----------
st.markdown(
    '<div class="hero-title">اسأل الكتاب</div>'
    '<div class="hero-sub">اكتب سؤالاً عن الحملة الفرنسية على مصر، وستأتيك الإجابة من الكتاب مع الفصل والصفحة.</div>',
    unsafe_allow_html=True,
)

# ---------- Example questions (empty state) ----------
if not st.session_state.messages and not st.session_state.pending:
    st.markdown('<div class="hint">ابدأ بأحد هذه الأسئلة، أو اكتب سؤالك في الأسفل:</div>', unsafe_allow_html=True)
    for i, example in enumerate(EXAMPLE_QUESTIONS):
        st.button(example, key=f"example_{i}", on_click=set_pending, args=(example,))

# ---------- History ----------
for msg in st.session_state.messages:
    avatar = "📖" if msg["role"] == "assistant" else "👤"
    with st.chat_message(msg["role"], avatar=avatar):
        if msg["role"] == "assistant":
            render_answer(msg["content"], msg.get("sources", []))
        else:
            st.markdown(msg["content"])

# ---------- New question ----------
question = st.chat_input("اكتب سؤالك عن الكتاب...")
if not question and st.session_state.pending:
    question, st.session_state.pending = st.session_state.pending, None

if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user", avatar="👤"):
        st.markdown(question)

    with st.chat_message("assistant", avatar="📖"):
        try:
            with st.spinner("جاري البحث في الكتاب وكتابة الإجابة..."):
                result = ask(question)
        except APIError as e:
            st.error(str(e))
        else:
            render_answer(result["answer"], result["sources"])
            st.session_state.messages.append(
                {"role": "assistant", "content": result["answer"], "sources": result["sources"]}
            )
