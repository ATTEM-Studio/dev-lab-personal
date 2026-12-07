"""Executable project-kit acceptance checks. No network or production data."""
import importlib.util
from pathlib import Path
import shutil
import sqlite3
import subprocess
import tempfile
import unittest
from contextlib import closing

ROOT=Path(__file__).resolve().parent / 'practice_kits'

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,ROOT/path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

class Kits(unittest.TestCase):
    def test_automation_csv_plan(self):
        a=load('organizer','python-automation/organizer.py')
        self.assertEqual(a.plan(['photo.JPG','report.csv','unknown']),
                         [('photo.JPG','사진'),('report.csv','문서'),('unknown','확인 필요')])
        self.assertEqual(a.spreadsheet_safe('=HYPERLINK("x")'),"'=HYPERLINK(\"x\")")
        self.assertEqual(a.spreadsheet_safe('normal.csv'),'normal.csv')

    def test_cafe_idempotency_stock_and_store_separation(self):
        c=load('cafe','cafe-orders/cafe.py')
        with tempfile.TemporaryDirectory() as temp, closing(c.connect(Path(temp)/'test.sqlite3')) as db:
            with db:
                db.executemany('INSERT INTO stores VALUES(?)',[('A',),('B',)])
                db.executemany('INSERT INTO stock VALUES(?,?,?)',[('A','빵',1),('B','빵',1)])
            one=c.place(db,'A','same','빵',1,3000)
            self.assertEqual(c.place(db,'A','same','빵',1,3000),one)
            with self.assertRaises(ValueError):c.place(db,'A','same','빵',1,3500)
            with self.assertRaises(ValueError):c.place(db,'A','next','빵',1,3000)
            with self.assertRaises(ValueError):c.place(db,'A','invalid','빵',True,3000)
            self.assertEqual(len(c.orders_for(db,'A')),1)
            self.assertEqual(len(c.orders_for(db,'B')),0)
            c.place(db,'B','same','빵',1,3000)
            self.assertEqual(len(c.orders_for(db,'B')),1)
            self.assertEqual(db.execute('SELECT qty FROM stock WHERE store_id=?',('A',)).fetchone()[0],0)

    def test_backup_is_readable_and_not_overwritten(self):
        b=load('backup','service-ops/backup.py')
        with tempfile.TemporaryDirectory() as temp:
            src,dst=Path(temp)/'source.sqlite3',Path(temp)/'backup.sqlite3'
            with sqlite3.connect(src) as db:
                db.execute('CREATE TABLE orders(total INTEGER)')
                db.execute('INSERT INTO orders VALUES(6000)')
            result=b.snapshot(src,dst)
            self.assertEqual(result['integrity'],'ok')
            with sqlite3.connect(dst) as db:
                self.assertEqual(db.execute('SELECT SUM(total) FROM orders').fetchone()[0],6000)
            with self.assertRaises(FileExistsError):b.snapshot(src,dst)

    def test_ai_search_uses_a_real_source_or_declines(self):
        m=load('mentor','python-ai/mentor.py')
        self.assertEqual(m.answer('하단점 영업시간은?',m.DOCUMENTS)['source'],'manual-02')
        self.assertIsNone(m.answer('주차 요금은?',m.DOCUMENTS)['source'])

    @unittest.skipUnless(shutil.which('java'),'Java 17+ runtime not installed')
    def test_java_order_service(self):
        run=subprocess.run(['java',str(ROOT/'java-orders/Main.java')],capture_output=True,text=True,timeout=25)
        self.assertEqual(run.returncode,0,run.stderr)
        self.assertIn('변경된 재요청 거부',run.stdout)

if __name__=='__main__':unittest.main()
