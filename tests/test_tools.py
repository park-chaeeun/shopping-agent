"""기능 테스트. 실행: python -m pytest tests -v

Gemini를 호출하지 않으므로 무료 사용량이 줄지 않는다.
"""
import pytest

import agent
import init_db
import tools


@pytest.fixture(autouse=True)
def test_db(tmp_path, monkeypatch):
    """테스트마다 임시 DB를 새로 만들어 실제 DB를 건드리지 않는다."""
    path = tmp_path / "data" / "products.db"
    monkeypatch.setattr(init_db, "DB_PATH", path)
    monkeypatch.setattr(tools, "DB_PATH", path)
    init_db.init_db()


# ---------- 정상 상황 ----------

def test_01_product_count():
    """상품 30개가 저장된다."""
    assert tools.run_query("SELECT COUNT(*) AS n FROM products")[0]["n"] == 30


def test_02_search_with_conditions():
    """가격, 무게, 용도 조건에 맞는 상품만 검색된다."""
    result = tools.search_products(max_price=1000000, max_weight=1.5, usage="개발용")
    assert len(result.split("\n")) == 4
    assert "코딩북 14" in result
    assert "코딩북 15" not in result  # 1.65kg이라 제외되어야 함


def test_03_compare():
    """두 상품 중 더 저렴하고 가벼운 상품을 알려준다."""
    result = tools.compare_products(["가벼운북 14", "코딩북 14"])
    assert "가장 저렴한 상품: 가벼운북 14" in result
    assert "가장 가벼운 상품: 가벼운북 14" in result


def test_04_discount():
    """950,000원에서 10% 할인하면 855,000원이다."""
    assert "855,000원" in tools.calculate_discount("코딩북 14")


# ---------- 예외 상황 ----------

def test_05_no_result():
    """검색 결과가 없으면 조건 변경을 제안한다."""
    result = tools.search_products(max_price=100000)
    assert "검색 결과가 없습니다" in result
    assert "조건을 바꾸도록" in result


def test_06_negative_price():
    """가격이 음수면 오류를 안내한다."""
    assert tools.search_products(max_price=-1).startswith("오류")


def test_07_unknown_product():
    """등록되지 않은 상품이면 오류를 안내한다."""
    assert "등록되지 않은 상품" in tools.calculate_discount("없는노트북")


def test_08_compare_one_product():
    """상품 1개만으로는 비교할 수 없다."""
    assert tools.compare_products(["가벼운북 14"]).startswith("오류")


def test_09_empty_question():
    """빈 질문이면 입력을 요청하고 도구를 쓰지 않는다."""
    answer, steps, _ = agent.ask("   ")
    assert "질문을 입력" in answer
    assert steps == []


def test_10_quota_exceeded(monkeypatch):
    """Gemini 사용량이 초과되면 프로그램이 멈추지 않고 안내한다."""
    def fake_build_graph():
        raise RuntimeError("429 RESOURCE_EXHAUSTED")

    monkeypatch.setenv("GOOGLE_API_KEY", "test")
    monkeypatch.setattr(agent, "build_graph", fake_build_graph)
    answer, _, _ = agent.ask("노트북 추천해줘")
    assert "무료 사용량을 초과" in answer
