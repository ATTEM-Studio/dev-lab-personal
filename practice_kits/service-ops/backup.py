"""Safe, offline SQLite backup and verification lab."""
import argparse
import sqlite3
from pathlib import Path

def snapshot(source, destination):
    source,destination=Path(source),Path(destination)
    if not source.is_file() or source.resolve()==destination.resolve():
        raise ValueError('원본 DB가 존재하고 백업 경로와 달라야 합니다.')
    if destination.exists():
        raise FileExistsError('기존 백업을 덮어쓰지 않습니다.')
    destination.parent.mkdir(parents=True,exist_ok=True)
    try:
        with sqlite3.connect(f'file:{source}?mode=ro',uri=True) as original, sqlite3.connect(destination) as copy:
            original.backup(copy)
        with sqlite3.connect(destination) as check:
            integrity=check.execute('PRAGMA integrity_check').fetchone()[0]
            tables=[x[0] for x in check.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        if integrity!='ok': raise RuntimeError('백업 무결성 검사 실패')
        return {'integrity':integrity,'tables':tables,'bytes':destination.stat().st_size}
    except Exception:
        destination.unlink(missing_ok=True)
        raise

if __name__=='__main__':
    p=argparse.ArgumentParser(description='SQLite 원본을 다른 경로로 온라인 백업하고 무결성 검사')
    p.add_argument('source');p.add_argument('destination');a=p.parse_args()
    print(snapshot(a.source,a.destination))
