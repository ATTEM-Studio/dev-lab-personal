"""Reproducible exercises for the first personal lab in each track."""
import argparse
import csv
import io
import json
import sqlite3
from collections import Counter
from contextlib import closing

CSV = "store,amount\nA,1500\nB,5000\nA,2000\nB,invalid\n"
MEETINGS = (
    {"store":"A","action":"리포트 초안 만들기","source":"meeting-a:L2","due":None},
    {"store":"B","action":"실제 데이터 없는 요청","source":"","due":None},
)
ORDERS = (("A", 1500), ("B", 5000), ("A", 2000))

def sum_csv(raw):
    rows = csv.DictReader(io.StringIO(raw))
    if rows.fieldnames != ["store", "amount"]:
        raise ValueError("Expected store,amount header")
    totals, errors = Counter(), 0
    for row in rows:
        try:
            name = (row["store"] or "").strip()
            amount = int(row["amount"] or "")
            if not name or amount < 0 or None in row:
                raise ValueError("Invalid row")
        except ValueError:
            errors += 1
        else:
            totals[name] += amount
    return dict(totals), errors

def order_summary(store):
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE orders(store TEXT NOT NULL, amount INTEGER NOT NULL)")
        db.executemany("INSERT INTO orders VALUES (?, ?)", ORDERS)
        return db.execute("SELECT count(*), coalesce(sum(amount),0) FROM orders WHERE store=?", (store,)).fetchone()

def briefing(store):
    return [{k:r[k] for k in ("action","source","due")} for r in MEETINGS if r["store"]==store and r["source"]]

def main():
    p = argparse.ArgumentParser()
    p.add_argument("track", choices=("automation","fullstack","ax"))
    track = p.parse_args().track
    if track == "automation":
        totals,errors = sum_csv(CSV)
        result = {"totals":totals,"rejected_rows":errors}
    elif track == "fullstack":
        count,total = order_summary("A")
        result = {"store":"A","orders":count,"total":total}
    else:
        result = {"store":"A", "draft":briefing("A"),"approved":False}
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__ == "__main__": main()
