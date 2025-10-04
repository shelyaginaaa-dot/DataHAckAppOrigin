#!/usr/bin/env python3
"""
Запуск торгового бота с автообновлением токена
"""

import sys
import time
import signal
import logging
from pathlib import Path

# Загружаем ключи из pass.py
try:
    from pass_ import set_env_variables
    set_env_variables()
    print("✅ Ключи загружены из pass.py")
except ImportError:
    print("⚠️  Файл pass.py не найден. Используются переменные окружения.")
except Exception as e:
    print(f"❌ Ошибка загрузки ключей: {e}")

from llm_finam_client import LLMFinamClient

# Глобальная переменная для клиента
client = None

def signal_handler(signum, frame):
    """Обработчик сигналов для корректного завершения"""
    global client
    
    print(f"\n🛑 Получен сигнал {signum}, завершение работы...")
    
    if client:
        client.shutdown()
    
    print("✅ Завершение работы завершено")
    sys.exit(0)

def setup_logging():
    """Настройка логирования"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('trading_bot.log', encoding='utf-8')
        ]
    )

def interactive_mode():
    """Интерактивный режим работы с ботом"""
    global client
    
    print("\n🤖 ТОРГОВЫЙ БОТ С АВТООБНОВЛЕНИЕМ ТОКЕНА")
    print("=" * 50)
    print("Команды:")
    print("  - Любой торговый запрос (котировки, анализ, покупка и т.д.)")
    print("  - 'help' - помощь")
    print("  - 'quit' или 'exit' - выход")
    print("=" * 50)
    
    try:
        # Создаем клиент (автообновление токена запустится автоматически)
        print("🚀 Инициализация торгового бота...")
        client = LLMFinamClient()
        print("✅ Торговый бот готов к работе!")
        print("🔄 Автообновление токена активно (каждые 5 минут)")
        
        while True:
            try:
                # Получаем команду от пользователя
                user_input = input("\n💬 Ваша команда: ").strip()
                
                if not user_input:
                    continue
                
                # Обрабатываем специальные команды
                if user_input.lower() in ['quit', 'exit', 'выход']:
                    break
                elif user_input.lower() == 'help':
                    show_help()
                    continue
                
                # Обрабатываем торговую команду
                print("🤖 Обработка команды...")
                response = client.process_message(user_input)
                
                print("\n📊 Ответ:")
                print("-" * 40)
                print(response)
                print("-" * 40)
                
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"❌ Ошибка обработки команды: {e}")
                logging.error(f"Ошибка обработки команды: {e}")
    
    except Exception as e:
        print(f"❌ Ошибка инициализации: {e}")
        logging.error(f"Ошибка инициализации: {e}")
    
    finally:
        if client:
            client.shutdown()

def show_help():
    """Показать справку"""
    print("""
📋 ДОСТУПНЫЕ КОМАНДЫ:

💰 ТОРГОВЫЕ ОПЕРАЦИИ:
   • "купи 10 GAZP" - покупка акций
   • "продай 5 SBER" - продажа акций
   • "мой портфель" - состояние портфеля
   • "мои ордера" - активные ордера

📊 РЫНОЧНЫЕ ДАННЫЕ:
   • "котировка GAZP" - текущая цена
   • "стакан SBER" - биржевой стакан
   • "свечи LKOH за день" - исторические данные

📈 ТЕХНИЧЕСКИЙ АНАЛИЗ:
   • "анализ GAZP за неделю" - анализ за период
   • "неделя в днях SBER" - период + таймфрейм
   • "месяц в часах LKOH" - гибкие настройки

🔄 МУЛЬТИКОМАНДЫ:
   • "купи GAZP и продай SBER" - несколько операций
   • "котировка LKOH и портфель" - комбинированные запросы

🔧 СИСТЕМНЫЕ:
   • "help" - эта справка
   • "quit" или "exit" - выход

💡 ОСОБЕННОСТИ:
   • Токен обновляется автоматически каждые 5 минут
   • Все операции проходят через Finam API
   • Поддержка естественного языка
""")

def batch_mode(commands_file: str):
    """Пакетный режим выполнения команд из файла"""
    global client
    
    commands_path = Path(commands_file)
    if not commands_path.exists():
        print(f"❌ Файл команд не найден: {commands_file}")
        return
    
    print(f"📁 Выполнение команд из файла: {commands_file}")
    
    try:
        # Создаем клиент
        client = LLMFinamClient()
        
        # Читаем и выполняем команды
        with open(commands_path, 'r', encoding='utf-8') as f:
            commands = [line.strip() for line in f if line.strip() and not line.startswith('#')]
        
        print(f"📋 Найдено команд: {len(commands)}")
        
        for i, command in enumerate(commands, 1):
            print(f"\n🧪 Команда {i}/{len(commands)}: {command}")
            
            try:
                response = client.process_message(command)
                print(f"✅ Результат: {response[:100]}...")
            except Exception as e:
                print(f"❌ Ошибка: {e}")
            
            # Небольшая пауза между командами
            time.sleep(1)
    
    except Exception as e:
        print(f"❌ Ошибка пакетного режима: {e}")
    finally:
        if client:
            client.shutdown()

def main():
    """Главная функция"""
    # Настраиваем обработчики сигналов
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Настраиваем логирование
    setup_logging()
    
    # Проверяем аргументы командной строки
    if len(sys.argv) > 1:
        if sys.argv[1] == '--batch' and len(sys.argv) > 2:
            batch_mode(sys.argv[2])
        elif sys.argv[1] == '--help':
            print("""
Использование:
  python run_with_auto_token.py                    - интерактивный режим
  python run_with_auto_token.py --batch file.txt   - пакетный режим
  python run_with_auto_token.py --help             - эта справка
""")
        else:
            print(f"❌ Неизвестный аргумент: {sys.argv[1]}")
            print("Используйте --help для справки")
    else:
        # Интерактивный режим по умолчанию
        interactive_mode()

if __name__ == "__main__":
    main()