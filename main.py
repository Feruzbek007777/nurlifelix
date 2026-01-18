# -*- coding: utf-8 -*-
"""Run file (minimal)."""

from config import validate_config
from bot import run


if __name__ == "__main__":
    validate_config()
    run()
