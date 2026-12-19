"""本地开发：同时启动后端与前端 dev server（一步到位）。"""
from __future__ import annotations
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
env = dict(os.environ, PYTHONPATH=str(ROOT / "backend"))
cmds = [[sys.executable, "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"],
        ["npm", "run", "dev"]]
procs = [subprocess.Popen(c, cwd=ROOT / ("." if i == 0 else "frontend"), env=env)
         for i, c in enumerate(cmds)]
print("后端 http://127.0.0.1:8000  ·  前端 http://127.0.0.1:5173")
try:
    for p in procs: p.wait()
except KeyboardInterrupt:
    for p in procs: p.terminate()
