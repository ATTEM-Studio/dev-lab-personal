"""Rebuild course JSON, runnable chapter bindings, and offline coursebooks."""
import subprocess
import sys
from pathlib import Path

root=Path(__file__).resolve().parent
for script in ("content_builder.py","build_week_lessons.py","export_coursebooks.py"):
    subprocess.run([sys.executable,str(root/script)],check=True,cwd=root)
