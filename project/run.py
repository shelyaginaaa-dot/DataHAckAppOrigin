#!/usr/bin/env python3
"""
Скрипт для запуска торгового бота
Автоматически запускает MCP-сервер и GUI
"""

import subprocess
import sys
import time
import threading
import requests
from pathlib import Path

def check_dependencies():
    """Проверка установленных зависимостей"""
    print("🔍 Проверка зависимостей...")
    
    try:
        import fastapi
        import uvicorn
        import PySide6
        import requests
        print("✅ Все зависимости установлены")
        return True
    except ImportError as e:
        print(f"❌ Отсутствует зависимость: {e}")
        print("Установите зависимости: pip install -r requirements.txt")
        return False

def start_mcp_server():
    """Запуск MCP-сервера в отдельном потоке"""
    print("🚀 Запуск MCP-сервера...")
    
    try:
        subprocess.run([
            sys.executable, "-m", "uvicorn", 
            "mcp_server:app", 
            "--reload", 
            "--port", "8000",
            "--host", "0.0.0.0",
            "--reload-exclude", "gui.py",
            "--reload-exclude", "config.py",
            "--reload-exclude", "*.pyc",
            "--reload-exclude", "__pycache__"
        ], check=True)
    except subprocess.CalledProcessError as e:
        print(f"❌ Ошибка запуска MCP-сервера: {e}")
    except KeyboardInterrupt:
        print("🛑 MCP-сервер остановлен")

def wait_for_server(max_attempts=30):
    """Ожидание готовности MCP-сервера"""
    print("⏳ Ожидание готовности MCP-сервера...")
    
    for attempt in range(max_attempts):
        try:
            response = requests.get("http://localhost:8000/health", timeout=2)
            if response.status_code == 200:
                print("✅ MCP-сервер готов")
                return True
        except requests.exceptions.RequestException:
            pass
        
        time.sleep(1)
        print(f"   Попытка {attempt + 1}/{max_attempts}...")
    
    print("❌ MCP-сервер не отвечает")
    return False

def start_gui():
    """Запуск GUI"""
    print("🖥️  Запуск GUI...")
    
    try:
        subprocess.run([sys.executable, "gui.py"], check=True)
    except subprocess.CalledProcessError as e:
        print(f"❌ Ошибка запуска GUI: {e}")
    except KeyboardInterrupt:
        print("🛑 GUI остановлен")

def main():
    """Главная функция"""
    print("🤖 Запуск Trading Bot Assistant")
    print("=" * 50)
    
    # Проверяем зависимости
    if not check_dependencies():
        sys.exit(1)
    
    # Проверяем наличие файлов
    required_files = ["mcp_server.py", "llm_client.py", "gui.py", "config.py"]
    for file in required_files:
        if not Path(file).exists():
            print(f"❌ Файл {file} не найден")
            sys.exit(1)
    
    print("✅ Все файлы найдены")
    
    # Запускаем MCP-сервер в отдельном потоке
    server_thread = threading.Thread(target=start_mcp_server, daemon=True)
    server_thread.start()
    
    # Ждем готовности сервера
    if not wait_for_server():
        print("❌ Не удалось запустить MCP-сервер")
        sys.exit(1)
    
    try:
        start_gui()
    except KeyboardInterrupt:
        print("\n🛑 Приложение остановлено пользователем")
    finally:
        print("👋 До свидания!")

if __name__ == "__main__":
    main()