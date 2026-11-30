#!/usr/bin/env python3
"""Send one prompt through the cached client and print the reply."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.llm import chat

prompt = " ".join(sys.argv[1:]) or 'Return exactly: {"ok":true}'
print(chat([{"role": "user", "content": prompt}], live=True))
