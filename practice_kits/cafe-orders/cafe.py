"""Offline SQLite order lab. Store ID is a test input, NOT authentication."""
import sqlite3
from pathlib import Path

SCHEMA = """CREATE TABLE IF NOT EXISTS stores(id TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS stock(store_id TEXT, item TEXT, qty INTEGER NOT NULL CHECK(qty>=0),
    PRIMARY KEY(store_id,item), FOREIGN KEY(store_id) REFERENCES stores(id));
CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY AUTOINCREMENT, store_id TEXT NOT NULL,
    request_id TEXT NOT NULL, item TEXT NOT NULL, qty INTEGER NOT NULL CHECK(qty>0),
    unit_price INTEGER NOT NULL CHECK(unit_price>=0),
    UNIQUE(store_id,request_id), FOREIGN KEY(store_id) REFERENCES stores(id));"""

def connect(path):
    db=sqlite3.connect(path, timeout=5)
    db.execute('PRAGMA foreign_keys=ON')
    db.execute('PRAGMA busy_timeout=5000')
    db.executescript(SCHEMA)
    return db

def place(db, store_id, request_id, item, qty, unit_price):
    if type(qty) is not int or qty<=0 or type(unit_price) is not int or unit_price<0:
        raise ValueError('수량은 양수, 단가는 0 이상의 정수여야 합니다.')
    if not request_id or len(request_id)>80: raise ValueError('요청 ID를 확인하세요.')
    with db:
        existing=db.execute('SELECT id,item,qty,unit_price FROM orders WHERE store_id=? AND request_id=?',
                            (store_id,request_id)).fetchone()
        if existing:
            if existing[1:]!=(item,qty,unit_price): raise ValueError('같은 요청 ID의 내용이 다릅니다.')
            return existing[0]
        changed=db.execute('UPDATE stock SET qty=qty-? WHERE store_id=? AND item=? AND qty>=?',
                           (qty,store_id,item,qty)).rowcount
        if changed!=1: raise ValueError('재고가 부족하거나 메뉴가 없습니다.')
        return db.execute('INSERT INTO orders(store_id,request_id,item,qty,unit_price) VALUES(?,?,?,?,?)',
                          (store_id,request_id,item,qty,unit_price)).lastrowid

def orders_for(db, store_id):
    return db.execute('SELECT id,item,qty,unit_price,qty*unit_price AS total FROM orders WHERE store_id=? ORDER BY id',
                      (store_id,)).fetchall()

if __name__=='__main__':
    path=Path(__file__).with_name('sample.sqlite3')
    with connect(path) as db:
        db.executemany('INSERT OR IGNORE INTO stores(id) VALUES(?)',[('하단점',),('만덕점',)])
        db.execute('INSERT OR IGNORE INTO stock(store_id,item,qty) VALUES(?,?,?)',('하단점','소금빵',3))
        db.execute('INSERT OR IGNORE INTO stock(store_id,item,qty) VALUES(?,?,?)',('만덕점','소금빵',2))
        print('주문 ID:',place(db,'하단점','request-01','소금빵',2,3000))
        print('같은 요청 재시도:',place(db,'하단점','request-01','소금빵',2,3000))
        print('하단점 주문:',orders_for(db,'하단점'))
        print('만덕점 주문:',orders_for(db,'만덕점'))
        print('남은 재고:',db.execute('SELECT qty FROM stock WHERE store_id=? AND item=?',('하단점','소금빵')).fetchone()[0])
