#!/usr/bin/env python3
"""
Извлечение топ-300 тикеров для промпта LLM
"""

import json
import sys
import os

def extract_top_tickers():
    """Извлекаем топ-300 тикеров из полного списка"""
    print("🔥 ИЗВЛЕЧЕНИЕ ТОП-300 ТИКЕРОВ")
    print("=" * 40)
    
    # Читаем полный список
    try:
        with open("all_tickers.json", "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        print("❌ Файл all_tickers.json не найден. Запустите get_all_tickers.py")
        return None
    
    equities = data.get("equities", {})
    others = data.get("others", {})
    
    print(f"📊 Всего акций: {len(equities)}")
    print(f"📊 Других инструментов: {len(others)}")
    
    # Приоритетные тикеры (самые популярные/известные)
    priority_tickers = [
        "SBER", "SBERP", "GAZP", "LKOH", "ROSN", "GMKN", "AFLT", "VTBR", 
        "PHOR", "MTSS", "NVTK", "NLMK", "MAGN", "ALRS", "CHMF", "RTKM",
        "TATN", "TATNP", "SNGS", "SNGSP", "MOEX", "PLZL", "IRAO", "FEES",
        "TRNFP", "HYDR", "RUAL", "POLY", "CBOM", "PIKK", "FIVE", "OZON",
        "TCSG", "HHRU", "MAIL", "QIWI", "DSKY", "FIXP", "RSTI", "UPRO",
        "BSPB", "TRMK", "LIFE", "MGNT", "DIXY", "LENT", "MVID", "RNFT"
    ]
    
    # Собираем топ тикеры
    top_tickers = {}
    
    # Сначала добавляем приоритетные
    for ticker in priority_tickers:
        if ticker in equities:
            top_tickers[ticker] = equities[ticker]
    
    # Добавляем остальные акции до 300
    for ticker, info in sorted(equities.items()):
        if len(top_tickers) >= 300:
            break
        if ticker not in top_tickers:
            top_tickers[ticker] = info
    
    print(f"✅ Отобрано топ-тикеров: {len(top_tickers)}")
    
    return top_tickers

def generate_smart_prompt(top_tickers):
    """Генерация умного промпта"""
    print(f"\n📝 ГЕНЕРАЦИЯ УМНОГО ПРОМПТА")
    print("=" * 40)
    
    # Группируем по секторам для удобства
    sectors = {
        "Банки и финансы": ["SBER", "SBERP", "VTBR", "CBOM", "BSPB", "TCSG"],
        "Нефть и газ": ["GAZP", "LKOH", "ROSN", "NVTK", "SNGS", "SNGSP", "TATN", "TATNP"],
        "Металлургия": ["GMKN", "NLMK", "MAGN", "ALRS", "CHMF", "RUAL", "POLY"],
        "Телеком и IT": ["MTSS", "RTKM", "MAIL", "OZON", "HHRU", "QIWI", "DSKY"],
        "Транспорт": ["AFLT", "TRMK"],
        "Энергетика": ["HYDR", "IRAO", "FEES", "TRNFP"],
        "Ритейл": ["MGNT", "DIXY", "LENT", "MVID", "FIVE", "PIKK"],
        "Химия и удобрения": ["PHOR"],
        "Биржи": ["MOEX"],
        "Другие": []
    }
    
    # Распределяем тикеры по секторам
    sector_tickers = {sector: [] for sector in sectors}
    unassigned = []
    
    for ticker, info in sorted(top_tickers.items()):
        assigned = False
        for sector, sector_list in sectors.items():
            if ticker in sector_list:
                sector_tickers[sector].append((ticker, info))
                assigned = True
                break
        if not assigned:
            unassigned.append((ticker, info))
    
    # Добавляем неназначенные в "Другие"
    sector_tickers["Другие"] = unassigned[:50]  # Ограничиваем
    
    # Генерируем промпт
    prompt_lines = [
        "РОССИЙСКИЕ АКЦИИ НА МОСКОВСКОЙ БИРЖЕ (MISX):",
        "=" * 50,
        "",
        f"ПОПУЛЯРНЫЕ ИНСТРУМЕНТЫ (топ-{len(top_tickers)} из 215 доступных):",
        ""
    ]
    
    # Добавляем по секторам
    for sector, tickers_list in sector_tickers.items():
        if not tickers_list:
            continue
            
        prompt_lines.append(f"{sector}:")
        for ticker, info in tickers_list[:20]:  # Максимум 20 на сектор
            symbol = info['symbol']
            name = info['name']
            prompt_lines.append(f"- {symbol} - {name}")
        
        if len(tickers_list) > 20:
            prompt_lines.append(f"  ... и еще {len(tickers_list) - 20} в этом секторе")
        
        prompt_lines.append("")
    
    prompt_lines.extend([
        "ВАЖНЫЕ ПРАВИЛА:",
        "=" * 20,
        "1. Выше показаны ПОПУЛЯРНЫЕ тикеры, но НЕ ВСЕ доступные",
        "2. Всего доступно 215 акций на MISX - можешь пробовать и другие",
        "3. Если тикера нет в списке выше - попробуй угадать формат TICKER@MISX",
        "4. Яндекс (YNDX) НЕ торгуется на Московской бирже",
        "5. Apple, Tesla и другие зарубежные - только на зарубежных биржах",
        "6. Если не уверен в тикере - попробуй, система сама скажет если не найдет",
        "7. Формат всегда: TICKER@MISX для российских акций",
        "",
        "СТРАТЕГИЯ ПОИСКА:",
        "- Сначала ищи в списке выше",
        "- Если нет - попробуй логичный тикер (например, Роснано = RUSNANO@MISX)",
        "- Система автоматически проверит существование тикера",
        ""
    ])
    
    return "\n".join(prompt_lines)

def main():
    """Основная функция"""
    # Извлекаем топ тикеры
    top_tickers = extract_top_tickers()
    
    if not top_tickers:
        return
    
    # Генерируем умный промпт
    smart_prompt = generate_smart_prompt(top_tickers)
    
    # Сохраняем
    with open("smart_tickers_prompt.txt", "w", encoding="utf-8") as f:
        f.write(smart_prompt)
    
    print("✅ Сохранено: smart_tickers_prompt.txt")
    
    # Показываем статистику
    print(f"\n📊 СТАТИСТИКА:")
    print(f"   Топ тикеров в промпте: {len(top_tickers)}")
    print(f"   Всего доступно акций: 215")
    print(f"   Покрытие: {len(top_tickers)/215*100:.1f}%")
    
    print(f"\n🎯 ГОТОВО!")
    print("Теперь LLM знает популярные тикеры, но может пробовать и другие!")

if __name__ == "__main__":
    main()