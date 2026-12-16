# 💻 노트북 추천 비서 (AI 쇼핑 상품 추천 Agent)

예산, 무게, 용도를 자연어로 말하면 AI Agent가 데이터베이스에서 노트북을 찾아 비교하고 추천해 주는 서비스입니다.

![노트북 추천 화면](docs/screenshot1.png)

## 만든 이유

노트북을 고를 때는 가격, 무게, RAM, 용도를 한꺼번에 비교해야 해서 어렵습니다. 원하는 조건을 말로 설명하면 알맞은 상품을 찾아 이유와 함께 추천해 주는 비서를 만들었습니다.

## 주요 기능

- 자연어에서 가격, 무게, RAM, 용도 조건을 뽑아 상품 검색
- 상품 2~3개 비교와 추천 이유 설명
- 할인이 적용된 최종 가격 계산
- 검색 결과가 없으면 조건 변경 제안
- 앞 대화를 이어서 질문 가능 (예: "그중에서 제일 추천하는 건 할인하면 얼마야?")
- Agent가 호출한 도구, 입력값, 결과를 화면에 표시

## 기술 스택

| 기술 | 역할 |
|---|---|
| LangGraph | Agent의 상태 관리, 조건 분기, 반복 |
| LangChain | LLM 연동, Tool Calling |
| Gemini (gemini-3.1-flash-lite) | 조건 분석, 도구 선택, 답변 작성 |
| SQLite | 상품 30개 저장 |
| Streamlit | 채팅 화면 |
| pytest | 기능 테스트 |

## Agent 동작 방식

```mermaid
flowchart TD
    A[사용자 질문] --> B[agent: Gemini가 판단]
    B --> C{도구가 필요한가?}
    C -->|Yes| D[tools: 도구 실행]
    D --> B
    C -->|No| E[최종 답변]
```

| Tool | 기능 |
|---|---|
| `search_products` | 가격, 무게, RAM, 용도로 상품 검색 및 필터링 |
| `compare_products` | 상품 2~3개의 상세 정보 비교 |
| `calculate_discount` | 할인이 적용된 최종 가격 계산 |

자세한 구조는 [시스템 구성도](docs/architecture.md)에 있습니다.

## 실행 방법

Windows, Python 3.12 기준입니다.

**1. 내려받기**

```powershell
git clone https://github.com/park-chaeeun/shopping-agent.git
cd shopping-agent
```

**2. 패키지 설치**

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

**3. API 키 설정**

[Google AI Studio](https://aistudio.google.com)에서 Gemini API 키를 발급받습니다. `.env.example`을 복사해 `.env` 파일을 만들고 키를 넣습니다.

```text
GOOGLE_API_KEY=발급받은키
```

**4. 상품 데이터 만들기**

```powershell
.venv\Scripts\python init_db.py
```

**5. 실행**

```powershell
.venv\Scripts\python -m streamlit run app.py
```

브라우저에서 `http://localhost:8501`로 접속합니다.

## 테스트

```powershell
.venv\Scripts\python -m pytest tests -v
```

정상 상황 4건과 예외 상황 6건을 확인합니다. Gemini를 호출하지 않아 API 사용량이 줄지 않습니다. 결과는 [테스트 결과서](docs/test_result.md)에 있습니다.

## 예외 처리

| 상황 | 처리 |
|---|---|
| 검색 결과 없음 | 조건 변경 제안 |
| 잘못된 입력, 없는 상품 | 도구가 오류 이유를 돌려주고 Agent가 안내 |
| 빈 질문 | 질문 입력 요청 |
| API 키 없음, 사용량 초과 | 프로그램을 멈추지 않고 안내 문구 표시 |
| 도구 호출 무한 반복 | 최대 실행 횟수(12번)를 넘으면 중단하고 안내 |

![검색 결과가 없을 때](docs/screenshot2.png)

## 폴더 구조

```text
shopping-agent/
├── app.py               # Streamlit 화면
├── agent.py             # LangGraph Agent
├── tools.py             # Agent가 사용하는 도구 3개
├── init_db.py           # 상품 데이터 생성
├── tests/
│   └── test_tools.py    # 기능 테스트 10건
├── docs/
│   ├── architecture.md  # 시스템 구성도
│   ├── test_result.md   # 테스트 결과서
│   ├── screenshot1.png
│   └── screenshot2.png
├── .env.example         # 환경변수 예시
├── requirements.txt
└── README.md
```

## 한계

- 모든 상품은 학습용으로 만든 가상 데이터이며 실제로 구매할 수 없습니다.
- 노트북 한 종류만 추천합니다.
- LLM을 사용하므로 같은 질문에도 답변 문장이 조금씩 다를 수 있습니다.
