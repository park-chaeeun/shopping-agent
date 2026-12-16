"""Streamlit 화면. 실행: python -m streamlit run app.py"""
import pandas as pd
import streamlit as st

from agent import ask
from init_db import init_db
from tools import DB_PATH, run_query

st.set_page_config(page_title="노트북 추천 비서", page_icon="💻")

EXAMPLES = [
    "100만원 이하, 1.5kg 이하 파이썬 개발용 노트북 추천해줘",
    "가벼운북 14랑 코딩북 14 비교해줘",
    "10만원 이하 노트북 있어?",
]

# 다른 사람이 처음 실행해도 바로 쓸 수 있게 DB가 없으면 만든다
if not DB_PATH.exists():
    init_db()

# Streamlit은 입력할 때마다 코드를 처음부터 다시 실행하므로 대화를 session_state에 보관한다
if "chat" not in st.session_state:
    st.session_state.chat = []  # 화면에 보여줄 대화
    st.session_state.history = []  # Agent에게 넘겨줄 대화 기록


def show_steps(steps):
    """Agent가 어떤 도구를 왜 썼는지 확인할 수 있게 호출 내역을 보여준다."""
    if not steps:
        st.caption("🔧 이번 답변에는 도구를 사용하지 않았어요.")
        return
    with st.expander(f"🔧 Agent 작업 과정 (도구 {len(steps)}번 호출)", expanded=True):
        for i, step in enumerate(steps, 1):
            args = ", ".join(f"{k}={v}" for k, v in step["args"].items())
            st.markdown(f"**{i}. `{step['tool']}`**")
            st.text(f"입력값: {args or '없음'}")
            st.code(step["result"], language=None, wrap_lines=True)


def show_message(message):
    with st.chat_message(message["role"]):
        if message["role"] == "assistant":
            show_steps(message["steps"])
        st.markdown(message["content"].replace("~", "\\~"))  # 물결표가 취소선이 되는 것 방지


with st.sidebar:
    st.header("예시 질문")
    clicked = None
    for example in EXAMPLES:
        if st.button(example, width="stretch"):
            clicked = example
    st.divider()
    if st.button("🗑️ 새 대화 시작", width="stretch"):
        st.session_state.chat = []
        st.session_state.history = []

st.title("💻 노트북 추천 비서")
st.caption("예산, 무게, 용도를 알려주시면 알맞은 노트북을 찾아 비교해 드려요.")

with st.expander("📋 등록된 상품 전체 보기"):
    products = pd.DataFrame(
        run_query("SELECT name, price, weight, ram, storage, screen, battery, usage, discount_rate FROM products")
    )
    products.columns = ["상품명", "가격(원)", "무게(kg)", "RAM(GB)", "저장공간(GB)", "화면(인치)", "배터리(시간)", "용도", "할인율(%)"]
    st.dataframe(products, hide_index=True)

for message in st.session_state.chat:
    show_message(message)

question = st.chat_input("예: 100만원 이하 가벼운 노트북 추천해줘") or clicked
if question:
    user_message = {"role": "user", "content": question}
    st.session_state.chat.append(user_message)
    show_message(user_message)

    with st.spinner("상품을 찾고 비교하는 중이에요..."):
        answer, steps, st.session_state.history = ask(question, st.session_state.history)

    bot_message = {"role": "assistant", "content": answer, "steps": steps}
    st.session_state.chat.append(bot_message)
    show_message(bot_message)
