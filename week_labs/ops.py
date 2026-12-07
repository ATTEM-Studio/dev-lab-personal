"""서비스 운영: 24 local drills. Run: python -m week_labs.ops 1"""
import hashlib
import json
import sqlite3
import sys
import tempfile
from pathlib import Path


def w01():
    checks = {"health": True, "backup_age_hours": 2, "owner": "운영자"}
    assert checks["health"] and checks["backup_age_hours"] < 24 and checks["owner"]


def w02():
    release = {"version": "v2", "smoke": [200, 200, 200], "rollback": "v1"}
    assert all(status == 200 for status in release["smoke"])
    assert release["rollback"] != release["version"]


def w03():
    nodes = {"browser": ["api"], "api": ["db"], "db": []}
    assert nodes["browser"] == ["api"] and nodes["api"] == ["db"]


def w04():
    settings = {"dev": {"db": "dev.sqlite3"}, "prod": {"db": "prod.sqlite3"}}
    assert settings["dev"]["db"] != settings["prod"]["db"]


def w05():
    before = {"timeout": 3}; after = {**before, "timeout": 5}
    assert before["timeout"] == 3 and after["timeout"] == 5
    assert hashlib.sha256(repr(before).encode()).digest() != hashlib.sha256(repr(after).encode()).digest()


def w06():
    db = sqlite3.connect(":memory:"); db.execute("CREATE TABLE orders(store TEXT, total INT)")
    db.executemany("INSERT INTO orders VALUES(?,?)", [("A",100),("A",200),("B",999)])
    assert db.execute("SELECT SUM(total) FROM orders WHERE store=?", ("A",)).fetchone()[0] == 300
    db.close()


def w07():
    db=sqlite3.connect(":memory:"); db.execute("CREATE TABLE users(id INT PRIMARY KEY)")
    db.execute("INSERT INTO users VALUES(1)"); db.execute("ALTER TABLE users ADD COLUMN status TEXT DEFAULT 'active'")
    assert db.execute("SELECT status FROM users").fetchone()[0] == "active"
    db.close()


def w08():
    records = [{"store": "A", "id": 1}, {"store": "B", "id": 2}]
    get = lambda store: [r for r in records if r["store"] == store]
    assert get("A") == [records[0]] and records[1] not in get("A")


def w09():
    logs = [{"trace": "t1", "stage": "api"}, {"trace": "t1", "stage": "db"}, {"trace": "t2", "stage": "api"}]
    assert [r["stage"] for r in logs if r["trace"] == "t1"] == ["api", "db"]


def w10():
    responses = [100, 140, 190, 900]
    assert sorted(responses)[int(.75 * len(responses))] == 900
    assert max(responses) > 500  # 평균만 보면 느린 요청을 숨긴다.


def w11():
    failed = 3; total = 100
    def alert(rate): return rate > .02
    assert alert(failed / total) and not alert(1 / total)


def w12():
    timeline = [("10:00", "오류 감지"), ("10:03", "변경 중지"), ("10:08", "복구")]
    assert len(timeline) == 3 and timeline[-1][1] == "복구"


def w13():
    files = [("a", 2), ("b", 31)]  # 일 단위 백업 나이
    assert [name for name, age in files if age > 30] == ["b"]


def w14():
    with tempfile.TemporaryDirectory() as root:
        src = Path(root)/"original.sqlite"; dst = Path(root)/"restore.sqlite"
        db = sqlite3.connect(src); db.execute("CREATE TABLE x(n INT)"); db.execute("INSERT INTO x VALUES(7)"); db.commit()
        with sqlite3.connect(dst) as restored: db.backup(restored)
        db.close()
        assert sqlite3.connect(dst).execute("SELECT n FROM x").fetchone()[0] == 7


def w15():
    attempts = 0
    def call():
        nonlocal attempts
        attempts += 1
        if attempts == 1: raise TimeoutError()
        return "ok"
    try: call()
    except TimeoutError: result = call()
    assert result == "ok" and attempts == 2


def w16():
    requests=1200; price_per_1000=0.2
    budget=requests/1000*price_per_1000
    assert round(budget, 2) == .24 and budget < 1


def w17():
    config = {"python": "3.12", "app": "devlab", "port": 8000}
    assert json.loads(json.dumps(config)) == config
    assert config["port"] != 0


def w18():
    resources = {"app": ["volume", "database"], "volume": [], "database": []}
    assert set(resources["app"]) == {"volume", "database"}
    assert "volume" not in resources["database"]


def w19():
    stages = ["lint", "test", "build"]
    results = {"lint": True, "test": False, "build": True}
    assert not all(results[s] for s in stages)  # 실패한 테스트는 배포를 멈춘다.


def w20():
    canary = {"old": {"errors": 1, "total": 100}, "new": {"errors": 7, "total": 100}}
    error_rate = lambda p: p["errors"] / p["total"]
    assert error_rate(canary["new"]) > error_rate(canary["old"])
    assert error_rate(canary["new"]) > .05  # 점진 배포 중단


def w21():
    scope = {"user": "운영자", "goal": "10분 내 복원", "proof": "별도 DB 조회"}
    assert all(scope.values())


def w22():
    runbook = ["오류율 확인", "배포 중지", "백업 위치 확인", "복원", "상태 확인"]
    assert runbook.index("백업 위치 확인") < runbook.index("복원")


def w23():
    rehearsal = {"operator": "A", "reviewer": "B", "restored": True}
    assert rehearsal["operator"] != rehearsal["reviewer"] and rehearsal["restored"]


def w24():
    gates = {"backup": True, "rollback": True, "secret_check": False}
    assert not all(gates.values())  # 비밀정보 확인 전에는 출시 판정 불가


if __name__ == "__main__":
    week = int(sys.argv[1]) if len(sys.argv) == 2 else 0
    if not 1 <= week <= 24: raise SystemExit("사용법: python -m week_labs.ops 주차번호(1~24)")
    globals()[f"w{week:02d}"]()
    print(f"서비스 운영 WEEK {week:02d}: 정상·실패 경계 확인 통과")
