"""카페 주문 서비스: 24 executable checkpoints. Run: python -m week_labs.cafe 1"""
import hashlib
import json
import sqlite3
import sys
from collections import Counter
from datetime import datetime, timezone


def w01():
    orders = [{"id": 1, "status": "paid"}, {"id": 2, "status": "ready"}]
    assert Counter(o["status"] for o in orders) == {"paid": 1, "ready": 1}


def w02():
    store = {}
    def save(key, order):
        if key in store and store[key] != order: raise ValueError("요청 ID 충돌")
        store[key] = order
    save("r1", {"qty": 2}); save("r1", {"qty": 2})
    try: save("r1", {"qty": 3})
    except ValueError: pass
    else: raise AssertionError("중복 요청 변경 허용")


def w03():
    before = {"version": 1, "items": ["coffee"]}
    after = {**before, "version": 2, "items": before["items"] + ["bread"]}
    assert before["items"] == ["coffee"] and after["version"] == 2


def w04():
    def card(order): return f"<article><h2>주문 {order['id']}</h2><p>{order['status']}</p></article>"
    assert "<h2>" in card({"id": 3, "status": "paid"})


def w05():
    def change(status, event):
        allowed = {("paid", "prepare"): "preparing", ("preparing", "finish"): "ready"}
        if (status, event) not in allowed: raise ValueError("허용되지 않은 전환")
        return allowed[(status, event)]
    assert change("paid", "prepare") == "preparing"
    try: change("ready", "prepare")
    except ValueError: pass
    else: raise AssertionError("완료 주문을 다시 조리")


def w06():
    menu = {"latte": {"price": 4500, "stock": 2}}
    assert menu["latte"]["price"] * 2 == 9000
    assert menu["latte"]["stock"] >= 2 and menu["latte"]["stock"] < 3


def w07():
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE orders(store TEXT, total INTEGER)")
    db.executemany("INSERT INTO orders VALUES(?,?)", [("A", 100), ("B", 500), ("A", 200)])
    assert db.execute("SELECT SUM(total) FROM orders WHERE store=?", ("A",)).fetchone()[0] == 300
    db.close()


def w08():
    def create(payload):
        if type(payload.get("qty")) is not int or payload["qty"] <= 0: return 400, {"error": "수량"}
        return 201, {"id": 1, "qty": payload["qty"]}
    assert create({"qty": 2})[0] == 201 and create({"qty": 0})[0] == 400


def w09():
    def can_view(user, store): return user["role"] == "admin" or user["store"] == store
    assert can_view({"role": "staff", "store": "A"}, "A")
    assert not can_view({"role": "staff", "store": "A"}, "B")


def w10():
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE stock(qty INTEGER CHECK(qty>=0))"); db.execute("INSERT INTO stock VALUES(1)")
    assert db.execute("UPDATE stock SET qty=qty-1 WHERE qty>=1").rowcount == 1
    assert db.execute("UPDATE stock SET qty=qty-1 WHERE qty>=1").rowcount == 0
    db.close()


def w11():
    def total(price, qty):
        if type(qty) is not int or qty < 1: raise ValueError("수량")
        return price*qty
    assert total(4500, 2) == 9000
    for invalid in (0, True):
        try: total(4500, invalid)
        except ValueError: pass
        else: raise AssertionError("잘못된 수량 허용")


def w12():
    releases = {"v1": {"orders": 2}, "v2": {"orders": 3}}
    assert releases["v2"]["orders"] == 3
    active = "v2"; active = "v1"  # 장애가 확인되면 이전 버전으로 되돌린다.
    assert releases[active]["orders"] == 2


def w13():
    labels = {"paid": "결제 완료", "preparing": "제작 중", "ready": "픽업 가능"}
    assert all(labels.get(s) for s in ("paid", "preparing", "ready"))
    assert "unknown" not in labels


def w14():
    events = [{"request": "a", "error": None}, {"request": "b", "error": "stock"}]
    assert [e["request"] for e in events if e["error"]] == ["b"]


def w15():
    orders = [{"id": i} for i in range(1, 6)]
    def page(cursor, limit): return [o for o in orders if o["id"] > cursor][:limit]
    assert page(0, 2) == [{"id": 1}, {"id": 2}]
    assert page(2, 2) == [{"id": 3}, {"id": 4}]


def w16():
    def import_order(raw):
        if not all(k in raw for k in ("external_id", "amount")): return "검토"
        return {"source": "external", "id": raw["external_id"], "amount": raw["amount"]}
    assert import_order({"external_id": "x1", "amount": 100})["id"] == "x1"
    assert import_order({"amount": 100}) == "검토"


def w17():
    def answer(question): return "품절 여부 확인" if "재고" in question else "직원에게 확인"
    assert answer("재고 있어요?") == "품절 여부 확인"
    assert answer("환불해 주세요") == "직원에게 확인"  # AI 대체 응답을 안전하게 제한


def w18():
    context = {"store": "A", "stock": {"latte": 0}}
    def hint(item, ctx): return "품절" if ctx["stock"].get(item, 0) == 0 else "주문 가능"
    assert hint("latte", context) == "품절"


def w19():
    docs = [{"id": "policy", "text": "영수증이 있으면 환불"}, {"id": "menu", "text": "라떼 4500원"}]
    hit = [d for d in docs if "환불" in d["text"]]
    assert hit == [docs[0]] and hit[0]["id"] == "policy"


def w20():
    queries = [("라떼 가격", "menu"), ("환불 정책", "policy")]
    predicted = ["menu", "policy"]
    assert sum(a == b for (_, a), b in zip(queries, predicted)) / len(queries) == 1.0


def w21():
    goal = {"user": "카페 직원", "pain": "중복 주문", "measure": "중복 생성 0건"}
    assert all(goal.values())


def w22():
    orders = []; keys = set()
    def create(key, order):
        if key in keys: return "기존"
        keys.add(key); orders.append(order); return "생성"
    assert create("x", {"qty": 1}) == "생성" and create("x", {"qty": 1}) == "기존"
    assert len(orders) == 1


def w23():
    feedback = [("픽업 상태 이해", True), ("에러 원인 이해", False)]
    assert [title for title, ok in feedback if not ok] == ["에러 원인 이해"]


def w24():
    handoff = {"run": "python -m week_labs.cafe 24", "backup": "db.sqlite3", "rollback": "v1"}
    assert set(handoff) == {"run", "backup", "rollback"}


if __name__ == "__main__":
    week = int(sys.argv[1]) if len(sys.argv) == 2 else 0
    if not 1 <= week <= 24: raise SystemExit("사용법: python -m week_labs.cafe 주차번호(1~24)")
    globals()[f"w{week:02d}"]()
    print(f"카페 업무 도구 WEEK {week:02d}: 정상·실패 경계 확인 통과")
