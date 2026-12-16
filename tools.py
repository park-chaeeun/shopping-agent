"""Agent가 골라서 호출하는 도구(Tool) 모음.

함수 아래의 설명(docstring)을 LLM이 읽고 언제 어떤 도구를 쓸지 판단한다.
"""
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "data" / "products.db"
USAGES = ["사무용", "개발용", "학습용", "게임용", "영상편집용"]


def run_query(sql, params=()):
    """SQL을 실행하고 결과를 딕셔너리 목록으로 돌려준다."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = [dict(row) for row in conn.execute(sql, params)]
    conn.close()
    return rows


def format_product(p):
    """상품 1개를 LLM이 읽기 쉬운 한 줄로 바꾼다."""
    return (
        f"{p['name']} | {p['price']:,}원 | {p['weight']}kg | RAM {p['ram']}GB | "
        f"저장공간 {p['storage']}GB | {p['screen']}인치 | 배터리 {p['battery']}시간 | "
        f"용도: {p['usage']} | 할인율 {p['discount_rate']}%"
    )


def search_products(
    max_price: int = 0, max_weight: float = 0, min_ram: int = 0, usage: str = ""
) -> str:
    """조건에 맞는 노트북을 데이터베이스에서 최대 5개 검색한다.

    사용자가 말하지 않은 조건은 넣지 않는다.

    Args:
        max_price: 최대 가격(원). 예: 100만원이면 1000000
        max_weight: 최대 무게(kg). 예: 1.5
        min_ram: 최소 RAM 용량(GB). 예: 16
        usage: 용도. 사무용, 개발용, 학습용, 게임용, 영상편집용 중 하나
    """
    if max_price < 0 or max_weight < 0 or min_ram < 0:
        return "오류: 가격, 무게, RAM은 0보다 작을 수 없습니다."
    if usage and usage not in USAGES:
        return f"오류: 용도는 {', '.join(USAGES)} 중 하나여야 합니다."

    sql = "SELECT * FROM products WHERE 1=1"
    params = []
    if max_price:
        sql += " AND price <= ?"
        params.append(max_price)
    if max_weight:
        sql += " AND weight <= ?"
        params.append(max_weight)
    if min_ram:
        sql += " AND ram >= ?"
        params.append(min_ram)
    if usage:
        sql += " AND usage LIKE ?"
        params.append(f"%{usage}%")
    sql += " ORDER BY ram DESC, price ASC LIMIT 5"

    rows = run_query(sql, params)
    if not rows:
        info = run_query("SELECT MIN(price) AS price, MIN(weight) AS weight, MAX(ram) AS ram FROM products")[0]
        return (
            "검색 결과가 없습니다. 조건을 바꾸도록 사용자에게 제안하세요. "
            f"(참고: 전체 상품 중 최저가 {info['price']:,}원, "
            f"최소 무게 {info['weight']}kg, 최대 RAM {info['ram']}GB)"
        )
    return "\n".join(format_product(p) for p in rows)


def compare_products(names: list[str]) -> str:
    """노트북 2~3개의 상세 정보를 비교한다.

    Args:
        names: 비교할 상품의 정확한 이름 목록. 예: ["가벼운북 14", "코딩북 14"]
    """
    if not 2 <= len(names) <= 3:
        return "오류: 비교할 상품은 2~3개여야 합니다."

    found, missing = [], []
    for name in names:
        rows = run_query("SELECT * FROM products WHERE name = ?", (name.strip(),))
        if rows:
            found.append(rows[0])
        else:
            missing.append(name)
    if missing:
        return f"오류: 등록되지 않은 상품입니다: {', '.join(missing)}"

    cheapest = min(found, key=lambda p: p["price"])
    lightest = min(found, key=lambda p: p["weight"])
    lines = [format_product(p) for p in found]
    lines.append(f"가장 저렴한 상품: {cheapest['name']}")
    lines.append(f"가장 가벼운 상품: {lightest['name']}")
    return "\n".join(lines)


def calculate_discount(name: str) -> str:
    """노트북 1개의 할인이 적용된 최종 가격을 계산한다.

    Args:
        name: 상품의 정확한 이름. 예: "가벼운북 14"
    """
    rows = run_query("SELECT * FROM products WHERE name = ?", (name.strip(),))
    if not rows:
        return f"오류: 등록되지 않은 상품입니다: {name}"
    p = rows[0]
    final_price = p["price"] * (100 - p["discount_rate"]) // 100
    return f"{p['name']}: 정가 {p['price']:,}원, 할인율 {p['discount_rate']}%, 최종 가격 {final_price:,}원"


ALL_TOOLS = [search_products, compare_products, calculate_discount]


if __name__ == "__main__":
    print("[1] 100만원 이하, 1.5kg 이하, 개발용")
    print(search_products(max_price=1000000, max_weight=1.5, usage="개발용"))
    print("\n[2] 결과가 없는 경우 (10만원 이하)")
    print(search_products(max_price=100000))
    print("\n[3] 두 상품 비교")
    print(compare_products(["가벼운북 14", "코딩북 14"]))
    print("\n[4] 할인 가격")
    print(calculate_discount("가벼운북 14"))
