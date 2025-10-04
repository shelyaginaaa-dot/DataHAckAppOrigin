#!/usr/bin/env python3
"""
Получение актуальных тикеров для обновления промпта LLM
"""

import sys
import os
import logging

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

def get_popular_tickers():
    """Получение популярных тикеров для промпта"""
    print("🔍 ПОЛУЧЕНИЕ АКТУАЛЬНЫХ ТИКЕРОВ")
    print("=" * 50)
    
    # Создаём интеграцию
    integration = create_integration_from_config()
    if not integration:
        print("❌ Не удалось создать интеграцию")
        return
    
    # Популярные компании для поиска
    popular_companies = [
        "SBER", "Сбербанк", "Сбер",
        "GAZP", "Газпром", 
        "LKOH", "Лукойл",
        "ROSN", "Роснефть",
        "YNDX", "Яндекс",
        "MTSS", "МТС",
        "GMKN", "Норникель", "Норильский никель",
        "MOEX", "Московская биржа",
        "AFLT", "Аэрофлот",
        "VTBR", "ВТБ",
        "PHOR", "ФосАгро",
        "NVTK", "Новатэк",
        "TATN", "Татнефть",
        "MAGN", "ММК", "Магнитогорский",
        "NLMK", "НЛМК",
        "ALRS", "Алроса",
        "CHMF", "Северсталь",
        "RTKM", "Ростелеком",
        "SNGS", "Сургутнефтегаз"
    ]
    
    found_tickers = {}
    
    for company in popular_companies:
        print(f"\n🔍 Поиск: {company}")
        
        try:
            result = integration.search_assets(company, limit=5)
            
            if result.get("success", False):
                assets = result.get("assets", [])
                
                for asset in assets:
                    symbol = asset.get("symbol", "")
                    name = asset.get("name", "")
                    asset_type = asset.get("type", "")
                    
                    # Фильтруем только акции на MISX
                    if "@MISX" in symbol and asset_type == "EQUITIES":
                        ticker = symbol.split("@")[0]
                        found_tickers[ticker] = {
                            "symbol": symbol,
                            "name": name,
                            "type": asset_type
                        }
                        print(f"   ✅ {symbol}: {name}")
                        break
            else:
                print(f"   ❌ Не найден: {company}")
                
        except Exception as e:
            print(f"   💥 Ошибка поиска {company}: {e}")
    
    return found_tickers

def generate_prompt_update(tickers_dict):
    """Генерация обновления для промпта"""
    print(f"\n📝 ГЕНЕРАЦИЯ ОБНОВЛЕНИЯ ПРОМПТА")
    print("=" * 50)
    
    # Сортируем тикеры по алфавиту
    sorted_tickers = sorted(tickers_dict.items())
    
    # Генерируем список для промпта
    prompt_lines = [
        "АКТУАЛЬНЫЕ ТИКЕРЫ МОСКОВСКОЙ БИРЖИ (MISX):",
        "========================================",
        ""
    ]
    
    for ticker, info in sorted_tickers:
        symbol = info["symbol"]
        name = info["name"]
        prompt_lines.append(f"- {symbol} - {name}")
    
    prompt_lines.extend([
        "",
        "ВАЖНО:",
        "- Используй ТОЛЬКО эти тикеры для российских акций",
        "- Все тикеры должны быть в формате TICKER@MISX",
        "- Если пользователь спрашивает про компанию не из списка - сообщи что она недоступна",
        ""
    ])
    
    prompt_text = "\n".join(prompt_lines)
    
    print("📄 Сгенерированный текст для промпта:")
    print("-" * 40)
    print(prompt_text)
    
    # Сохраняем в файл
    with open("tickers_for_prompt.txt", "w", encoding="utf-8") as f:
        f.write(prompt_text)
    
    print(f"\n💾 Сохранено в файл: tickers_for_prompt.txt")
    
    return prompt_text

def main():
    """Основная функция"""
    # Получаем тикеры
    tickers = get_popular_tickers()
    
    if not tickers:
        print("❌ Не удалось получить тикеры")
        return
    
    print(f"\n📊 НАЙДЕНО ТИКЕРОВ: {len(tickers)}")
    print("=" * 30)
    
    for ticker, info in sorted(tickers.items()):
        print(f"✅ {ticker}: {info['name']}")
    
    # Генерируем обновление промпта
    prompt_update = generate_prompt_update(tickers)
    
    print(f"\n🎯 ГОТОВО!")
    print("Теперь можно обновить промпт LLM этой информацией")

if __name__ == "__main__":
    main()