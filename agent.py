"""LangGraph로 만든 쇼핑 상품 추천 Agent.

흐름: 시작 -> agent(LLM이 판단) -> 도구가 필요하면 tools -> 다시 agent -> ... -> 끝
"""
import os
import sqlite3

from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.errors import GraphRecursionError
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from tools import ALL_TOOLS

load_dotenv()

MODEL_NAME = "gemini-3.1-flash-lite"
MAX_STEPS = 12  # 무한 반복 방지: 노드를 최대 12번까지만 실행

SYSTEM_PROMPT = """당신은 노트북 쇼핑 추천 비서입니다. 항상 한국어 존댓말로 답합니다.

규칙:
1. 상품 정보는 반드시 도구로 조회한 결과만 사용하고, 없는 상품이나 사양을 지어내지 않습니다.
2. 사용자의 말에서 가격, 무게, RAM, 용도 조건을 뽑아 search_products를 호출합니다.
   용도 예시: 파이썬 개발 -> 개발용, 문서 작업 -> 사무용. 용도가 여러 개면 가장 중요한 것 하나로 검색합니다.
3. 검색 결과가 2개 이상이면 알맞은 상품을 최대 3개 골라 compare_products로 비교한 뒤 추천합니다.
4. 추천할 때는 상품마다 가격, 무게, 추천 이유를 설명하고 마지막에 가장 추천하는 1개를 알려줍니다.
5. 검색 결과가 없으면 어떤 조건을 어떻게 바꾸면 좋을지 제안합니다.
6. 할인이나 최종 가격을 물으면 calculate_discount를 사용하고 직접 계산하지 않습니다.
7. 노트북 쇼핑과 관계없는 질문에는 노트북 추천만 도와줄 수 있다고 안내합니다.
8. 사용자가 새로운 조건을 말하거나 상품이 있는지 물으면, 이전 대화에 결과가 있어도 반드시 search_products를 다시 호출합니다.
   이전 검색 결과는 전체 상품이 아니므로, 그것만 보고 "상품이 없다"거나 "가장 저렴하다"고 말하지 않습니다.
9. "10만원 이하 노트북 있어?"처럼 새로 찾는 질문이면 이전 조건(무게, 용도 등)은 빼고 이번에 말한 조건으로만 검색합니다.
"""


def build_graph():
    """State, Node, Edge를 연결해 Agent 그래프를 만든다."""
    llm = ChatGoogleGenerativeAI(model=MODEL_NAME, max_retries=2, timeout=60)
    llm_with_tools = llm.bind_tools(ALL_TOOLS)

    def agent_node(state: MessagesState):
        """LLM이 지금까지의 대화를 보고 도구를 부를지, 답변할지 판단한다."""
        messages = [SystemMessage(content=SYSTEM_PROMPT)] + state["messages"]
        return {"messages": [llm_with_tools.invoke(messages)]}

    graph = StateGraph(MessagesState)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", ToolNode(ALL_TOOLS))
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", tools_condition)  # 도구 필요? -> tools 또는 끝
    graph.add_edge("tools", "agent")
    return graph.compile()


def get_steps(messages):
    """메시지에서 도구 호출 내역(이름, 입력값, 결과)을 뽑아낸다."""
    results = {m.tool_call_id: m.text for m in messages if isinstance(m, ToolMessage)}
    steps = []
    for m in messages:
        if isinstance(m, AIMessage):
            for call in m.tool_calls:
                steps.append(
                    {"tool": call["name"], "args": call["args"], "result": results.get(call["id"], "")}
                )
    return steps


def ask(question, history=None):
    """질문 1개를 처리한다.

    돌려주는 값: (답변, 도구 호출 내역, 다음 질문에 넘겨줄 대화 기록)
    """
    history = history or []
    if not question.strip():
        return "질문을 입력해 주세요.", [], history
    if not (os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")):
        return "API 키가 없습니다. .env 파일에 GOOGLE_API_KEY를 넣어 주세요.", [], history

    try:
        result = build_graph().invoke(
            {"messages": history + [HumanMessage(content=question)]},
            {"recursion_limit": MAX_STEPS},
        )
    except GraphRecursionError:
        return "최대 실행 횟수를 넘어 작업을 멈췄습니다. 조건을 더 간단하게 말씀해 주세요.", [], history
    except sqlite3.OperationalError:
        return "상품 데이터가 없습니다. 먼저 init_db.py를 실행해 주세요.", [], history
    except Exception as e:
        if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
            return "Gemini 무료 사용량을 초과했습니다. 1분 뒤 다시 시도해 주세요.", [], history
        return f"오류가 발생했습니다: {e}", [], history

    messages = result["messages"]
    steps = get_steps(messages[len(history):])  # 이번 질문에서 생긴 내역만
    answer = messages[-1].text or "답변을 만들지 못했습니다. 다시 질문해 주세요."
    return answer, steps, messages


if __name__ == "__main__":
    history = []
    questions = [
        "100만원 이하 노트북 추천해줘. 주로 파이썬 개발과 문서 작업을 할 예정이고 1.5kg 이하였으면 좋겠어.",
        "그중에서 제일 추천하는 상품은 할인하면 얼마야?",
    ]
    for q in questions:
        answer, steps, history = ask(q, history)
        print(f"\n[질문] {q}")
        for i, s in enumerate(steps, 1):
            print(f"  ({i}) Tool 호출: {s['tool']} {s['args']}")
        print(f"[답변] {answer}")
