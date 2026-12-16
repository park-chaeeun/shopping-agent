# 시스템 구성도

## 전체 구조

```mermaid
flowchart TD
    U[사용자] --> S[app.py: Streamlit 화면]
    S -->|질문, 대화 기록| G[agent.py: LangGraph Agent]
    G <-->|판단, 답변 작성| L[Gemini API]
    G -->|도구 호출| T[tools.py]
    T --> T1[search_products]
    T --> T2[compare_products]
    T --> T3[calculate_discount]
    T1 --> DB[(SQLite: 상품 30개)]
    T2 --> DB
    T3 --> DB
    G -->|답변, 도구 호출 내역| S
```

## LangGraph 구성

```mermaid
flowchart TD
    START([시작]) --> A[agent]
    A --> C{도구가 필요한가?}
    C -->|Yes| T[tools]
    T --> A
    C -->|No| E([끝])
```

| 요소 | 구현 |
|---|---|
| State | `MessagesState`: 질문, LLM 응답, 도구 결과가 차례로 쌓이는 메시지 목록 |
| Node `agent` | Gemini가 State를 보고 도구를 호출할지, 답변할지 판단 |
| Node `tools` | Gemini가 고른 도구를 실행하고 결과를 State에 추가 |
| 조건 분기 | `tools_condition`: 도구 호출이 있으면 `tools`로, 없으면 끝으로 이동 |
| 반복 | `tools` 다음에 다시 `agent`로 돌아가 결과를 확인 |
| 최대 실행 횟수 | `recursion_limit` 12번. 넘으면 중단하고 이유를 안내 |

## 처리 예시

질문: "100만원 이하, 1.5kg 이하 파이썬 개발용 노트북 추천해줘"

1. `agent`: 조건을 뽑아 `search_products(max_price=1000000, max_weight=1.5, usage="개발용")` 선택
2. `tools`: DB에서 조건에 맞는 상품 4개 검색
3. `agent`: 결과에서 3개를 골라 `compare_products` 선택
4. `tools`: 세 상품을 비교해 가장 저렴한 상품과 가장 가벼운 상품 계산
5. `agent`: 더 필요한 도구가 없다고 판단하고 추천 답변 작성
