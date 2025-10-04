"""
Объяснение логики Backtrader при обработке условий
Показывает пошагово, как работает движок
"""

import json
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from json_strategy_engine import run_json_strategy

def create_debug_strategy():
    """Создаёт стратегию с подробным логированием"""
    
    strategy = {
        "rules": [
            {
                "conditions": [
                    {
                        "indicator": "crossover",
                        "operator": "crosses_up",
                        "fast_period": 10,
                        "slow_period": 20
                    },
                    {
                        "indicator": "rsi",
                        "operator": ">",
                        "value": 50,
                        "period": 14
                    }
                ],
                "logic": "AND",
                "action": "buy"
            }
        ]
    }
    
    return strategy

def explain_backtrader_logic():
    """Объясняет логику Backtrader"""
    
    print("🔍 КАК BACKTRADER ТОЛКУЕТ УСЛОВИЯ")
    print("=" * 60)
    
    print("""
    📋 СТРУКТУРА УСЛОВИЯ:
    {
        "conditions": [
            {
                "indicator": "crossover",
                "operator": "crosses_up", 
                "fast_period": 10,
                "slow_period": 20
            },
            {
                "indicator": "rsi",
                "operator": ">",
                "value": 50,
                "period": 14
            }
        ],
        "logic": "AND",
        "action": "buy"
    }
    """)
    
    print("\n🔬 ПОШАГОВАЯ ЛОГИКА BACKTRADER:")
    print("-" * 40)
    
    print("""
    1️⃣ ИНИЦИАЛИЗАЦИЯ (в __init__):
       - Создаёт индикаторы: crossover(10,20), rsi(14)
       - Вычисляет min_bars_required = max(20, 14) + 5 = 25
       - Пропускает первые 25 баров (разогрев)
    
    2️⃣ НА КАЖДОМ БАРЕ (в next()):
       - Увеличивает bar_count
       - Если bar_count < 25: return (пропуск)
       - Иначе: проверяет условия
    
    3️⃣ ПРОВЕРКА УСЛОВИЙ (в _check_conditions_group):
       - Берёт первое условие: crossover crosses_up
       - Вызывает _check_condition(crossover)
       - Берёт второе условие: rsi > 50  
       - Вызывает _check_condition(rsi)
       - Применяет логику AND: оба должны быть True
    
    4️⃣ ПРОВЕРКА CROSSOVER (в _check_condition):
       - Получает crossover_value = self.indicators['crossover'][0]
       - Проверяет pd.isna(crossover_value) → если NaN, return False
       - Проверяет operator == 'crosses_up' → return crossover_value > 0
       - crossover_value > 0 означает: MA(10) > MA(20) в данный момент
    
    5️⃣ ПРОВЕРКА RSI (в _check_condition):
       - Получает rsi_value = self.indicators['rsi'][0]
       - Проверяет pd.isna(rsi_value) → если NaN, return False
       - Проверяет operator == '>' → return rsi_value > 50
       - rsi_value > 50 означает: RSI больше 50
    
    6️⃣ ЛОГИКА AND:
       - Если crossover = True И rsi = True → условие срабатывает
       - Если любое = False → условие не срабатывает
    
    7️⃣ ВЫПОЛНЕНИЕ ДЕЙСТВИЯ:
       - Если условие сработало → выполняет action: "buy"
       - Если не сработало → переходит к следующему правилу
    """)
    
    print("\n🎯 КЛЮЧЕВЫЕ МОМЕНТЫ:")
    print("-" * 40)
    
    print("""
    ⚡ CROSSOVER ЛОГИКА:
    - crossover_value = 1  → MA(10) пересекла MA(20) вверх
    - crossover_value = -1 → MA(10) пересекла MA(20) вниз  
    - crossover_value = 0  → MA(10) = MA(20) (равны)
    
    ⚡ RSI ЛОГИКА:
    - rsi_value = 0-100    → значение RSI
    - rsi_value > 50       → RSI больше 50
    - rsi_value < 30       → RSI меньше 30 (перепроданность)
    
    ⚡ AND ЛОГИКА:
    - Оба условия должны быть True одновременно
    - Если хотя бы одно False → правило не срабатывает
    
    ⚡ РАЗОГРЕВ:
    - Первые 25 баров пропускаются (недостаточно данных)
    - После 25-го бара начинается проверка условий
    """)

def show_actual_values():
    """Показывает реальные значения индикаторов"""
    
    print("\n🔬 РЕАЛЬНЫЕ ЗНАЧЕНИЯ ИНДИКАТОРОВ:")
    print("=" * 60)
    
    # Создаём простые данные
    dates = pd.date_range('2024-01-01', periods=50, freq='D')
    data = pd.DataFrame({
        'Open': [100 + i * 0.5 + np.random.normal(0, 1) for i in range(50)],
        'High': [100 + i * 0.5 + np.random.normal(0, 1) + 1 for i in range(50)],
        'Low': [100 + i * 0.5 + np.random.normal(0, 1) - 1 for i in range(50)],
        'Close': [100 + i * 0.5 + np.random.normal(0, 1) for i in range(50)],
        'Volume': [np.random.randint(1000, 5000) for _ in range(50)]
    }, index=dates)
    
    print("📊 Пример данных (последние 10 баров):")
    print(data[['Close']].tail(10))
    
    print("\n🧮 РАСЧЁТ ИНДИКАТОРОВ:")
    print("-" * 40)
    
    # Рассчитываем индикаторы вручную для понимания
    close_prices = data['Close'].values
    
    # EMA(10) и EMA(20)
    ema_10 = []
    ema_20 = []
    
    # Простой расчёт EMA (упрощённый)
    alpha_10 = 2 / (10 + 1)
    alpha_20 = 2 / (20 + 1)
    
    ema_10_val = close_prices[0]
    ema_20_val = close_prices[0]
    
    for i, price in enumerate(close_prices):
        if i < 10:
            ema_10_val = close_prices[i]
        else:
            ema_10_val = alpha_10 * price + (1 - alpha_10) * ema_10_val
        
        if i < 20:
            ema_20_val = close_prices[i]
        else:
            ema_20_val = alpha_20 * price + (1 - alpha_20) * ema_20_val
        
        ema_10.append(ema_10_val)
        ema_20.append(ema_20_val)
    
    # Crossover
    crossover = []
    for i in range(1, len(ema_10)):
        if ema_10[i] > ema_20[i] and ema_10[i-1] <= ema_20[i-1]:
            crossover.append(1)  # Пересечение вверх
        elif ema_10[i] < ema_20[i] and ema_10[i-1] >= ema_20[i-1]:
            crossover.append(-1)  # Пересечение вниз
        else:
            crossover.append(0)  # Нет пересечения
    
    crossover.insert(0, 0)  # Первый бар
    
    print("📈 Последние 10 значений:")
    for i in range(-10, 0):
        idx = len(close_prices) + i
        print(f"   Бар {idx+1:2d}: Цена={close_prices[idx]:6.2f}, EMA10={ema_10[idx]:6.2f}, EMA20={ema_20[idx]:6.2f}, Crossover={crossover[idx]:2d}")
    
    print("\n🎯 ИНТЕРПРЕТАЦИЯ:")
    print("-" * 40)
    print("""
    Crossover = 1  → EMA(10) пересекла EMA(20) вверх (сигнал покупки)
    Crossover = -1 → EMA(10) пересекла EMA(20) вниз (сигнал продажи)  
    Crossover = 0  → Нет пересечения (ждать)
    
    RSI > 50 → Тренд восходящий (дополнительное подтверждение)
    RSI < 50 → Тренд нисходящий (осторожность)
    """)

def show_condition_flow():
    """Показывает поток проверки условий"""
    
    print("\n🔄 ПОТОК ПРОВЕРКИ УСЛОВИЙ:")
    print("=" * 60)
    
    print("""
    📋 НА КАЖДОМ БАРЕ (после разогрева):
    
    1️⃣ Получить текущие значения:
       - crossover_value = crossover[0]
       - rsi_value = rsi[0]
    
    2️⃣ Проверить crossover:
       - Если pd.isna(crossover_value): return False
       - Если crossover_value > 0: crossover_ok = True
       - Иначе: crossover_ok = False
    
    3️⃣ Проверить RSI:
       - Если pd.isna(rsi_value): return False  
       - Если rsi_value > 50: rsi_ok = True
       - Иначе: rsi_ok = False
    
    4️⃣ Применить логику AND:
       - Если crossover_ok AND rsi_ok: условие = True
       - Иначе: условие = False
    
    5️⃣ Выполнить действие:
       - Если условие = True: выполнить "buy"
       - Иначе: ничего не делать
    
    6️⃣ Перейти к следующему правилу (если есть)
    """)
    
    print("\n💡 ПРИМЕР РАБОТЫ:")
    print("-" * 40)
    print("""
    Бар 26: crossover = 1, rsi = 52
    → crossover_ok = True (1 > 0)
    → rsi_ok = True (52 > 50)  
    → условие = True AND True = True
    → ВЫПОЛНЯЕМ: buy()
    
    Бар 27: crossover = 0, rsi = 48
    → crossover_ok = False (0 не > 0)
    → rsi_ok = False (48 не > 50)
    → условие = False AND False = False
    → НЕ ДЕЛАЕМ НИЧЕГО
    
    Бар 28: crossover = 0, rsi = 55
    → crossover_ok = False (0 не > 0)
    → rsi_ok = True (55 > 50)
    → условие = False AND True = False
    → НЕ ДЕЛАЕМ НИЧЕГО
    """)

if __name__ == "__main__":
    explain_backtrader_logic()
    show_actual_values()
    show_condition_flow()
    
    print("\n✅ Объяснение завершено!")
    print("\n💡 Теперь вы понимаете, как Backtrader обрабатывает ваши условия!")