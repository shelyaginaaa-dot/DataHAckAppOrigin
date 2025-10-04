#!/usr/bin/env python3
"""
Скрипт запуска Finam Trading Bot GUI
Проверяет конфигурацию и запускает приложение
"""

import sys
import os

# Добавляем текущую директорию в PYTHONPATH
sys.path.insert(0, os.path.dirname(__file__))

import config


def check_environment():
    """Проверка окружения и конфигурации"""
    print("=" * 60)
    print("🚀 Запуск Finam Trading Bot")
    print("=" * 60)
    
    # Проверка Python версии
    if sys.version_info < (3, 10):
        print("❌ Требуется Python 3.10 или выше")
        print(f"   Текущая версия: {sys.version}")
        return False
    print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")
    
    # Проверка зависимостей
    try:
        import PySide6
        print(f"✅ PySide6 установлен")
    except ImportError:
        print("❌ PySide6 не установлен. Установите: pip install PySide6")
        return False
    
    try:
        import requests
        print(f"✅ requests установлен")
    except ImportError:
        print("❌ requests не установлен. Установите: pip install requests")
        return False
    
    # Проверка LLM конфигурации
    print("\n📝 Проверка LLM конфигурации...")
    llm_provider = config.DEFAULT_LLM
    print(f"   Провайдер: {llm_provider}")
    
    llm_config = config.LLM_CONFIGS.get(llm_provider, {})
    
    if llm_provider == "gigachat":
        auth_key = llm_config.get("auth_key", "")
        if auth_key:
            print(f"✅ GigaChat Auth Key установлен")
        else:
            print("⚠️  GigaChat Auth Key не установлен")
            print("   Установите: export GIGACHAT_AUTH_KEY='your_key'")
    
    elif llm_provider == "openai":
        api_key = llm_config.get("api_key", "")
        if api_key:
            print(f"✅ OpenAI API Key установлен")
        else:
            print("❌ OpenAI API Key не установлен")
            print("   Установите: export OPENAI_API_KEY='your_key'")
            return False
    
    # Проверка Finam API
    print("\n📊 Проверка Finam API...")
    finam_config = config.FINAM_CONFIG
    
    api_token = finam_config.get("api_token", "")
    if api_token:
        print(f"✅ Finam API Token установлен ({api_token[:10]}...)")
    else:
        print("⚠️  Finam API Token не установлен")
        print("   Установите: export FINAM_ACCESS_TOKEN='your_token'")
        print("   (Можно продолжить без токена для демо-режима)")
    
    account_id = finam_config.get("account_id", "")
    if account_id:
        print(f"✅ Account ID установлен: {account_id}")
    else:
        print("⚠️  Account ID не установлен")
        print("   Установите: export FINAM_ACCOUNT_ID='your_account'")
        print("   (Можно указать позже в интерфейсе)")
    
    print("\n" + "=" * 60)
    return True


def main():
    """Главная функция"""
    # Проверка окружения
    if not check_environment():
        print("\n❌ Проверка окружения не пройдена")
        print("   Исправьте ошибки и запустите снова")
        sys.exit(1)
    
    print("\n✅ Все проверки пройдены!")
    print("🚀 Запуск GUI...")
    print("=" * 60)
    print()
    
    # Импортируем и запускаем GUI
    try:
        from gui_finam import main as gui_main
        gui_main()
    except KeyboardInterrupt:
        print("\n\n👋 Приложение остановлено пользователем")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Ошибка запуска GUI: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
