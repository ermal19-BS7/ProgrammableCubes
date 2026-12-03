"""Pika hyrese e projektit: ekzekuton algoritmin universal per rastin e zgjedhur.

    python main.py --case ISS
    python main.py --case JWST
    python main.py --case Enterprise

Eshte e njejta gje si `python universal.py --case ...`.
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.exit(subprocess.call([sys.executable, os.path.join(ROOT, "universal.py")] + sys.argv[1:], cwd=ROOT))
