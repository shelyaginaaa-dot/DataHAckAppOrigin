#!/usr/bin/env python3
"""
Тест сгенерированной стратегии через JSON Strategy Engine
"""

import json
from json_strategy_engine import run_json_strategy

# Загружаем стратегию из файла
with open('strategy_example_1.json', 'r', encoding='utf-8') as f:
    strategy = json.load(f)

print("=" * 70)
print("🚀 BACKTEST: RSI MEAN REVERSION STRATEGY")
print("=" * 70)

print(f"\n📋 Стратегия: {strategy['name']}")
print(f"📝 Описание: {strategy['description']}")

print("\n📊 Правила:")
for i, rule in enumerate(strategy['rules'], 1):
    action = rule['action'].upper()
    print(f"   {i}. {action}:")
    for cond in rule.get('conditions', []):
        indicator = cond['indicator'].upper()
        operator = cond['operator']
        value = cond['value']
        period = cond.get('period', 'default')
        print(f"      - {indicator}({period}) {operator} {value}")

print("\n" + "=" * 70)
print("🔧 Параметры бектеста:")
print("   Источник данных: synthetic (trending)")
print("   Период: 200 дней")
print("   Начальный капитал: $10,000")
print("=" * 70)

# Запускаем бектест
print("\n⏳ Запуск бектеста...\n")

# Конвертируем обратно в JSON строку
strategy_json = json.dumps(strategy)

# Создаём синтетические данные
from json_strategy_engine import JSONStrategyEngine
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

# Используем встроенную генерацию данных
engine = JSONStrategyEngine()
data = engine.create_test_data(days=200)

# Запускаем
results = run_json_strategy(
    strategy_json=strategy_json,
    data=data,
    initial_cash=10000.0
)

print("\n" + "=" * 70)
print("📈 РЕЗУЛЬТАТЫ БЕКТЕСТА")
print("=" * 70)

if 'error' in results:
    print(f"\n❌ ОШИБКА: {results['error']}")
else:
    initial = results['initial_cash']
    final = results['final_cash']
    pnl = final - initial
    
    print(f"\n💰 Финансовые показатели:")
    print(f"   Начальный капитал: ${initial:,.2f}")
    print(f"   Конечный капитал:  ${final:,.2f}")
    print(f"   Прибыль/Убыток:    ${pnl:,.2f}")
    print(f"   Доходность:        {results['total_return']:.2f}%")
    print(f"   Sharpe Ratio:      {results['sharpe_ratio']}")
    print(f"   Max Drawdown:      {results['max_drawdown']}")
    
    # Анализ сделок
    trades = results.get('trades', {})
    total_trades = trades.get('total', {}).get('total', 0)
    
    print(f"\n📊 Статистика сделок:")
    print(f"   Всего сделок:      {total_trades}")
    
    if total_trades > 0:
        won = trades.get('won', {})
        lost = trades.get('lost', {})
        
        total_won = won.get('total', 0)
        total_lost = lost.get('total', 0)
        
        win_rate = (total_won / total_trades * 100) if total_trades > 0 else 0
        
        print(f"   Прибыльных:        {total_won} ({win_rate:.1f}%)")
        print(f"   Убыточных:         {total_lost}")
        
        if 'pnl' in won:
            avg_win = won['pnl'].get('average', 0)
            print(f"   Средняя прибыль:   ${avg_win:.2f}")
        
        if 'pnl' in lost:
            avg_loss = lost['pnl'].get('average', 0)
            print(f"   Средний убыток:    ${avg_loss:.2f}")
    
    print("\n" + "=" * 70)
    
    # Оценка результатов
    if pnl > 0:
        print("✅ СТРАТЕГИЯ ПРИБЫЛЬНА!")
    else:
        print("❌ Стратегия убыточна")
    
    if total_trades > 0:
        if win_rate > 50:
            print(f"✅ Win rate выше 50% ({win_rate:.1f}%)")
        else:
            print(f"⚠️  Win rate ниже 50% ({win_rate:.1f}%)")
    else:
        print("⚠️  Нет завершённых сделок")
    
    print("=" * 70)
