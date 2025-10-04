#!/usr/bin/env python3
"""
Запуск полной системы торгового бота
Автоматически запускает MCP сервер и GUI
"""

import subprocess
import sys
import time
import threading
import requests
from pathlib import Path

def start_mcp_server():
    """Запуск MCP сервера в отдельном потоке"""
    print("🚀 Запуск MCP сервера...")
    
    try:
        subprocess.run([
            sys.executable, "mcp_server.py"
        ], check=True)
    except subprocess.CalledProcessError as e:
        print(f"❌ Ошибка запуска MCP сервера: {e}")
    except KeyboardInterrupt:
        print("🛑 MCP сервер остановлен")

def wait_for_mcp_server(max_attempts=30):
    """Ожидание готовности MCP сервера"""
    print("⏳ Ожидание готовности MCP сервера...")
    
    for attempt in range(max_attempts):
        try:
            response = requests.get("http://localhost:8000/health", timeout=2)
            if response.status_code == 200:
                print("✅ MCP сервер готов")
                return True
        except requests.exceptions.RequestException:
            pass
        
        time.sleep(1)
        print(f"   Попытка {attempt + 1}/{max_attempts}...")
    
    print("❌ MCP сервер не отвечает")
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

def test_system():
    """Тест полной системы"""
    print("🧪 Тестирование системы...")
    
    try:
        from llm_client import LLMClient
        
        client = LLMClient("gigachat")
        
        # Тест торговой команды
        print("📈 Тест торговой команды...")
        response = client.process_message("Цена BTC")
        print(f"Ответ: {response}")
        
        if "BTC" in response and "цена" in response.lower():
            print("✅ Торговая команда работает")
            return True
        else:
            print("⚠️  Торговая команда не работает")
            return False
            
    except Exception as e:
        print(f"❌ Ошибка тестирования: {e}")
        return False

def main():
    """Главная функция"""
    print("🤖 ЗАПУСК ПОЛНОЙ СИСТЕМЫ ТОРГОВОГО БОТА")
    print("=" * 60)
    
    # Проверяем файлы
    required_files = ["mcp_server.py", "gui.py", "llm_client.py", "config.py"]
    missing_files = [f for f in required_files if not Path(f).exists()]
    
    if missing_files:
        print(f"❌ Отсутствуют файлы: {', '.join(missing_files)}")
        return
    
    print("✅ Все файлы найдены")
    
    # Запускаем MCP сервер в отдельном потоке
    server_thread = threading.Thread(target=start_mcp_server, daemon=True)
    server_thread.start()
    
    # Ждем готовности сервера
    if not wait_for_mcp_server():
        print("❌ Не удалось запустить MCP сервер")
        return
    
    # Тестируем систему
    if not test_system():
        print("⚠️  Система работает не полностью")
    else:
        print("✅ Система работает корректно")
    
    # Запускаем GUI
    try:
        start_gui()
    except KeyboardInterrupt:
        print("\n🛑 Система остановлена пользователем")
    finally:
        print("👋 До свидания!")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n👋 Программа прервана пользователем")
    except Exception as e:
        print(f"\n❌ Критическая ошибка: {e}")
        sys.exit(1)