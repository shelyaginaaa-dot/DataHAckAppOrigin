#!/usr/bin/env python3
"""
Скрипт запуска GUI с бектестингом - ПОЛНАЯ ВЕРСИЯ
"""

import os
import sys

# Устанавливаем API ключ
os.environ['OPENROUTER_API_KEY'] = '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'

# Запускаем GUI
from gui_full_features import main

if __name__ == "__main__":
    print("=" * 70)
    print("🚀 TRADING BOT GUI - FULL EDITION")
    print("=" * 70)
    print(f"\n✅ API ключ установлен")
    print(f"📂 Рабочая директория: {os.getcwd()}")
    print(f"\n🎨 Вкладка 'Торговля' включает:")
    print(f"   ✅ Чат с торговым ботом")
    print(f"   ✅ Быстрые команды")
    print(f"   ✅ Аудио настройки (скорость, громкость, голос)")
    print(f"   ✅ Лог событий")
    print(f"   ✅ Переключение темы")
    print(f"\n🎨 Вкладка 'Бектест' включает:")
    print(f"   ✅ Описание стратегии текстом")
    print(f"   ✅ Параметры тестирования")
    print(f"   ✅ Детальные результаты")
    print(f"\n{'=' * 70}\n")
    
    main()
