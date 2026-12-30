"""Ortak test yardımcıları. Bu klasör elle de çalıştırılabilir: python -m tests.calistir"""
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
if str(KOK) not in sys.path:
    sys.path.insert(0, str(KOK))
