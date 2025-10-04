#!/usr/bin/env python3
"""
Получение ВСЕХ тикеров из Finam API для LLM
Без всяких приоритетов - все что есть в API!
"""

import sys
import os
import logging
import json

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

from finam_api_integration import create_integration_from_config

# Настройка логирования
logging.basicConfig(level=logging.WARNING, format='%(levelname)s: %(message)s')

def get_all_tickers():
    """Получение ВСЕХ тикеров из Finam API"""
    print("🔥 ПОЛУЧЕНИЕ ВСЕХ ТИКЕРОВ ИЗ FINAM API")
    print("=" * 60)
    
    # Создаём интеграцию
    integration = create_integration_from_config()
    if not integration:
        print("❌ Не удалось создать интеграцию")
        return None
    
    print("📡 Получаем полный список инструментов...")
    
    try:
        # Получаем ВСЕ инструменты
        all_assets = integration.api_client.get_assets(integration.jwt_token)
        
        if not all_assets:
            print("❌ Не удалось получить список инструментов")
            return None
        
        print(f"✅ Получено инструментов: {len(all_assets)}")
        
        # Фильтруем и группируем
        equity_tickers = {}  # Акции
        other_tickers = {}   # Остальное (облигации, фьючерсы и т.д.)
        
        for asset in all_assets:
            symbol = asset.get('symbol', '')
            name = asset.get('name', '')
            asset_type = asset.get('type', '')
            
            if not symbol or not name:
                continue
            
            # Разделяем по типам
            if asset_type == 'EQUITIES' and '@MISX' in symbol:
                # Акции на Московской бирже
                ticker = symbol.split('@')[0]
                equity_tickers[ticker] = {
                    'symbol': symbol,
                    'name': name,
                    'type': asset_type
                }
            else:
                # Все остальное
                ticker = symbol.split('@')[0] if '@' in symbol else symbol
                other_tickers[ticker] = {
                    'symbol': symbol,
                    'name': name,
                    'type': asset_type
                }
        
        print(f"📊 Акций (EQUITIES@MISX): {len(equity_tickers)}")
        print(f"📊 Других инструментов: {len(other_tickers)}")
        
        return {
            'equities': equity_tickers,
            'others': other_tickers,
            'total': len(all_assets)
        }
        
    except Exception as e:
        print(f"❌ Ошибка получения тикеров: {e}")
        return None

def generate_full_prompt(tickers_data):
    """Генерация полного промпта со ВСЕМИ тикерами"""
    print(f"\n📝 ГЕНЕРАЦИЯ ПОЛНОГО ПРОМПТА")
    print("=" * 40)
    
    if not tickers_data:
        return None
    
    equities = tickers_data['equities']
    others = tickers_data['others']
    
    # Сортируем по алфавиту
    sorted_equities = sorted(equities.items())
    sorted_others = sorted(others.items())
    
    # Генерируем промпт
    prompt_lines = [
        "ПОЛНЫЙ СПИСОК ИНСТРУМЕНТОВ FINAM API:",
        "=" * 50,
        "",
        f"ВСЕГО ИНСТРУМЕНТОВ: {tickers_data['total']}",
        f"АКЦИЙ НА МОСКОВСКОЙ БИРЖЕ (MISX): {len(equities)}",
        f"ДРУГИХ ИНСТРУМЕНТОВ: {len(others)}",
        "",
        "РОССИЙСКИЕ АКЦИИ (EQUITIES@MISX):",
        "-" * 40
    ]
    
    # Добавляем акции
    for ticker, info in sorted_equities:
        symbol = info['symbol']
        name = info['name']
        prompt_lines.append(f"- {symbol} - {name}")
    
    prompt_lines.extend([
        "",
        "ДРУГИЕ ИНСТРУМЕНТЫ (облигации, фьючерсы, валюта):",
        "-" * 50
    ])
    
    # Добавляем остальные (первые 100, чтобы не перегрузить)
    for i, (ticker, info) in enumerate(sorted_others):
        if i >= 100:  # Ограничиваем для промпта
            prompt_lines.append(f"... и еще {len(others) - 100} инструментов")
            break
        
        symbol = info['symbol']
        name = info['name']
        asset_type = info['type']
        prompt_lines.append(f"- {symbol} - {name} ({asset_type})")
    
    prompt_lines.extend([
        "",
        "ПРАВИЛА ДЛЯ LLM:",
        "=" * 20,
        "1. Используй ТОЛЬКО тикеры из этого списка",
        "2. Для российских акций используй формат TICKER@MISX",
        "3. Если пользователь спрашивает про компанию не из списка - сообщи что недоступна",
        "4. При поиске по названию ищи в списке выше",
        "5. Популярные тикеры: SBER@MISX, GAZP@MISX, LKOH@MISX, ROSN@MISX",
        ""
    ])
    
    return "\n".join(prompt_lines)

def save_tickers_data(tickers_data):
    """Сохранение данных в разных форматах"""
    print(f"\n💾 СОХРАНЕНИЕ ДАННЫХ")
    print("=" * 30)
    
    # JSON для программного использования
    with open("all_tickers.json", "w", encoding="utf-8") as f:
        json.dump(tickers_data, f, ensure_ascii=False, indent=2)
    print("✅ Сохранено: all_tickers.json")
    
    # Простой список акций
    equities = tickers_data['equities']
    with open("equity_tickers.txt", "w", encoding="utf-8") as f:
        for ticker, info in sorted(equities.items()):
            f.write(f"{info['symbol']}\t{info['name']}\n")
    print("✅ Сохранено: equity_tickers.txt")
    
    # CSV для Excel
    with open("all_tickers.csv", "w", encoding="utf-8") as f:
        f.write("Ticker,Symbol,Name,Type\n")
        
        # Акции
        for ticker, info in sorted(equities.items()):
            f.write(f"{ticker},{info['symbol']},{info['name']},{info['type']}\n")
        
        # Остальное
        for ticker, info in sorted(tickers_data['others'].items()):
            f.write(f"{ticker},{info['symbol']},{info['name']},{info['type']}\n")
    
    print("✅ Сохранено: all_tickers.csv")

def main():
    """Основная функция"""
    # Получаем все тикеры
    tickers_data = get_all_tickers()
    
    if not tickers_data:
        print("❌ Не удалось получить тикеры")
        return
    
    # Сохраняем данные
    save_tickers_data(tickers_data)
    
    # Генерируем промпт
    prompt_text = generate_full_prompt(tickers_data)
    
    if prompt_text:
        # Сохраняем промпт
        with open("full_tickers_prompt.txt", "w", encoding="utf-8") as f:
            f.write(prompt_text)
        
        print("✅ Сохранено: full_tickers_prompt.txt")
        
        # Показываем статистику
        print(f"\n📊 СТАТИСТИКА:")
        print(f"   Всего инструментов: {tickers_data['total']}")
        print(f"   Акций на MISX: {len(tickers_data['equities'])}")
        print(f"   Других инструментов: {len(tickers_data['others'])}")
        
        print(f"\n🎯 ГОТОВО!")
        print("Теперь можно обновить промпт LLM полным списком тикеров!")
        
        # Показываем примеры акций
        print(f"\n📋 ПРИМЕРЫ НАЙДЕННЫХ АКЦИЙ:")
        equities = tickers_data['equities']
        for i, (ticker, info) in enumerate(sorted(equities.items())):
            if i >= 10:
                print(f"   ... и еще {len(equities) - 10}")
                break
            print(f"   {info['symbol']} - {info['name']}")

if __name__ == "__main__":
    main()