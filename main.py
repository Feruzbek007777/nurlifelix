# -*- coding: utf-8 -*-
"""Run file (minimal)."""

from config import validate_config
from bot import run
from telebot import apihelper




if __name__ == "__main__":
    validate_config()
    apihelper.CONNECT_TIMEOUT = 60
    apihelper.READ_TIMEOUT = 60
    run()
