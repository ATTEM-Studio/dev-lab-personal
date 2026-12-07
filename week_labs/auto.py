"""생활 자동화: 24 executable checkpoints. Run: python -m week_labs.auto 1"""
import csv
import hashlib
import io
import json
import re
import sqlite3
import sys
import tempfile
from collections import Counter
from datetime import date
from pathlib import Path


def w01():
    files = ["receipt.pdf", "menu.JPG", "no_extension"]
    category = lambda x: "사진" if x.lower().endswith((".jpg", ".png")) else "문서" if x.lower().endswith(".pdf") else "검토"
    assert list(map(category, files)) == ["문서", "사진", "검토"]
    assert category("unknown") == "검토"  # 알 수 없는 파일은 삭제하지 않는다.


def w02():
    rows = [{"category": "재료", "amount": 1200}, {"category": "재료", "amount": 800}, {"category": "배송", "amount": 500}]
    totals = {key: sum(x["amount"] for x in rows if x["category"] == key) for key in {r["category"] for r in rows}}
    assert totals == {"재료": 2000, "배송": 500}
    assert sum(totals.values()) == sum(r["amount"] for r in rows)


def w03():
    steps = [("수신", 3), ("분류", 2), ("검토", 5)]
    assert sum(minutes for _, minutes in steps) == 10
    assert max(steps, key=lambda x: x[1])[0] == "검토"  # 자동화 전 병목 파악


def w04():
    def safe_name(name):
        clean = re.sub(r"[^\w.-]", "_", name.strip())
        return clean if clean not in ("", ".", "..") else "검토필요"
    assert safe_name("../영수증 1.pdf") == ".._영수증_1.pdf"
    assert safe_name("  ") == "검토필요"


def w05():
    with tempfile.TemporaryDirectory() as root:
        src = Path(root) / "in"; dst = Path(root) / "out"
        src.mkdir(); dst.mkdir(); (src / "a.txt").write_text("원본")
        plan = [(src / "a.txt", dst / "a.txt")]
        assert plan[0][0].read_text() == "원본" and not plan[0][1].exists()
        # dry-run은 파일을 옮기지 않는다. 실제 이동 전에 계획을 눈으로 확인한다.


def w06():
    with tempfile.TemporaryDirectory() as root:
        p = Path(root) / "note.txt"; p.write_text("원본")
        backup = p.with_suffix(".bak"); backup.write_bytes(p.read_bytes())
        p.write_text("잘못된 수정"); p.write_bytes(backup.read_bytes())
        assert p.read_text() == "원본"


def w07():
    rows = list(csv.DictReader(io.StringIO("id,amount\n1,1200\n2,\n")))
    valid = [r for r in rows if r["amount"].isdigit()]
    rejected = [r for r in rows if not r["amount"].isdigit()]
    assert len(valid) == 1 and rejected[0]["id"] == "2"


def w08():
    def amount(raw):
        text = raw.replace(",", "").strip()
        if not text.isdigit(): raise ValueError("금액 형식")
        return int(text)
    assert amount(" 1,200 ") == 1200
    try: amount("1,2x0")
    except ValueError: pass
    else: raise AssertionError("잘못된 금액을 허용함")


def w09():
    rows = [("A", 100), ("A", 100), ("A", 120)]
    seen = set(); unique = []; review = []
    for key, value in rows:
        if (key, value) in seen: continue
        if any(k == key for k, _ in unique): review.append((key, value))
        else: unique.append((key, value)); seen.add((key, value))
    assert unique == [("A", 100)] and review == [("A", 120)]


def w10():
    rows = [("2026-11-30", 500), ("2026-12-01", 200), ("2026-12-02", 300)]
    result = Counter()
    for day, amount in rows: result[day[:7]] += amount
    assert dict(result) == {"2026-11": 500, "2026-12": 500}


def w11():
    report = {"count": 2, "total": 1500, "skipped": 1}
    text = f"처리 {report['count']}건 / 합계 {report['total']:,}원 / 검토 {report['skipped']}건"
    assert text == "처리 2건 / 합계 1,500원 / 검토 1건"


def w12():
    executions = {"2026-12-01:daily"}
    def run(key):
        if key in executions: return "건너뜀"
        executions.add(key); return "실행"
    assert run("2026-12-01:daily") == "건너뜀"
    assert run("2026-12-02:daily") == "실행"


def w13():
    template = "{name}님, {month}월 합계는 {total}원입니다."
    assert template.format(name="민지", month=12, total=2000) == "민지님, 12월 합계는 2000원입니다."
    try: template.format(name="민지", month=12)
    except KeyError: pass
    else: raise AssertionError("누락 필드 감지 실패")


def w14():
    def alert(total, threshold): return total >= threshold
    assert alert(10001, 10000) and not alert(9999, 10000)
    assert alert(10000, 10000)  # 경계값을 명시적으로 결정한다.


def w15():
    def adapter(payload):
        if payload.get("status") != "ok": raise ValueError("외부 오류")
        return payload["items"]
    assert adapter({"status": "ok", "items": [1]}) == [1]
    try: adapter({"status": "error", "items": []})
    except ValueError: pass
    else: raise AssertionError("외부 오류 무시")


def w16():
    attempts = []
    def flaky():
        attempts.append(1)
        if len(attempts) < 3: raise TimeoutError()
        return "완료"
    result = None
    for _ in range(3):
        try: result = flaky(); break
        except TimeoutError: continue
    assert result == "완료" and len(attempts) == 3


def w17():
    def receive(event, seen):
        if event["id"] in seen: return "중복"
        seen.add(event["id"]); return event["type"]
    seen = set()
    assert receive({"id": "e1", "type": "order"}, seen) == "order"
    assert receive({"id": "e1", "type": "order"}, seen) == "중복"


def w18():
    records = [{"run": "r1", "status": "ok"}, {"run": "r2", "status": "error"}]
    assert [x["run"] for x in records if x["status"] == "error"] == ["r2"]
    assert all("run" in x and "status" in x for x in records)


def w19():
    def redact(data): return {k: ("***" if k in {"phone", "token"} else v) for k, v in data.items()}
    assert redact({"phone": "01012345678", "amount": 100}) == {"phone": "***", "amount": 100}


def w20():
    rows = [{"day": "월", "amount": 100}, {"day": "화", "amount": 200}]
    evidence = sum(r["amount"] for r in rows)
    draft = f"이틀 합계 {evidence}원"
    assert draft == "이틀 합계 300원"  # 요약 문장은 원자료와 대조한다.


def w21():
    spec = {"input": "expense.csv", "output": "monthly.csv", "failure": "bad_rows.csv"}
    assert set(spec) == {"input", "output", "failure"}
    assert spec["failure"] != spec["output"]


def w22():
    def pipeline(rows):
        clean = [int(x) for x in rows if x.isdigit()]
        return {"total": sum(clean), "rejected": len(rows)-len(clean)}
    assert pipeline(["120", "bad", "80"]) == {"total": 200, "rejected": 1}


def w23():
    saved = {"last_id": 2, "total": 300}
    remaining = [(2, 200), (3, 400)]
    for ident, amount in remaining:
        if ident > saved["last_id"]: saved["total"] += amount; saved["last_id"] = ident
    assert saved == {"last_id": 3, "total": 700}


def w24():
    start = 12; end = 4  # 분 단위, 실제 운영에서는 동일 작업을 여러 번 측정한다.
    assert start - end == 8 and (start - end) / start > .5
    handoff = {"run": "python -m week_labs.auto 24", "backup": "복구 리허설", "owner": "담당자"}
    assert all(handoff.values())


if __name__ == "__main__":
    week = int(sys.argv[1]) if len(sys.argv) == 2 else 0
    if not 1 <= week <= 24: raise SystemExit("사용법: python -m week_labs.auto 주차번호(1~24)")
    globals()[f"w{week:02d}"]()
    print(f"생활 자동화 WEEK {week:02d}: 정상·실패 경계 확인 통과")
