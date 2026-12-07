"""Adapt the workspace preview port to the local learning server."""
import argparse
import os
import subprocess
import sys

parser = argparse.ArgumentParser()
parser.add_argument("--port", default=os.environ.get("PORT", "5173"))
parser.add_argument("--host", nargs="?", const="0.0.0.0", default="0.0.0.0")
args, _ = parser.parse_known_args()
sys.exit(subprocess.call([sys.executable, "server.py", "--port", str(args.port), "--host", args.host]))
