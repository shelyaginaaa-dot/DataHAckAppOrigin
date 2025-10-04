#!/usr/bin/env python3
"""
Скрипт запуска GUI с автоматической загрузкой ключей из pass.py
"""

import sys
import os

# Добавляем текущую директорию в PYTHONPATH
sys.path.insert(0, os.path.dirname(__file__))

# Загружаем ключи из pass.py
try:
    from pass_ import set_env_variables
    set_env_variables()
    print("✅ Ключи загружены из pass.py\n")
except ImportError:
    print("⚠️  Файл pass.py не найден. Используются переменные окружения.\n")
except Exception as e:
    print(f"❌ Ошибка загрузки ключей: {e}\n")

# Запускаем основной скрипт
from run_finam_gui import main

if __name__ == "__main__":
    main()
