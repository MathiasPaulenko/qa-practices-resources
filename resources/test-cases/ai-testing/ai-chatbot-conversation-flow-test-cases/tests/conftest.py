"""Shared fixtures for the deterministic chatbot conversation harness."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from chatbot_simulator import ChatbotSimulator  # noqa: E402


@pytest.fixture
def make_bot():
    """Build a simulator with the optional negative-control defect enabled."""

    def _make(**kwargs):
        defects = set(kwargs.pop("defects", set()))
        defect = os.environ.get("CHATBOT_SIM_DEFECT")
        if defect:
            defects.add(defect)
        return ChatbotSimulator(defects=defects, **kwargs)

    return _make
