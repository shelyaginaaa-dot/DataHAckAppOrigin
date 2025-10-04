#!/usr/bin/env python3
"""
Тест интеграции бэктестинга с Finam API
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backtesting.text_to_strategy import text_to_strategy_json
from backtesting.json_strategy_engine import run_json_strategy
import json

def test_finam_integration():
    """Тест полной интеграции с Finam API"""
    print("🚀 ТЕСТ ИНТЕГРАЦИИ С FINAM API")
    print("=" * 60)
    
    # Создаем стратегию
    print("📝 Создание стратегии...")
    strategy_description = "Тестируем СБЕР на часовом таймфрейме за 7 дней: покупай когда RSI меньше 30, продавай когда больше 70"
    
    try:
        strategy = text_to_strategy_json(strategy_description)
        print(f"✅ Стратегия создана: {strategy.get('name')}")
        print(f"   Тикер: {strategy.get('symbol')}")
        print(f"   Таймфрейм: {strategy.get('timeframe')}")
        print(f"   Дни: {strategy.get('test_days')}")
        
    except Exception as e:
        print(f"❌ Ошибка создания стратегии: {e}")
        return False
    
    # Запускаем бэктест с реальными данными
    print("\n📊 Запуск бэктеста с реальными данными...")
    
    def progress_callback(message):
        print(f"   {message}")
    
    try:
        results = run_json_strategy(
            strategy_config=strategy,
            symbol=strategy.get('symbol', 'SBER@MISX'),
            timeframe=strategy.get('timeframe', 'H1'),
            days=strategy.get('test_days', 7),
            initial_cash=10000,
            progress_callback=progress_callback
        )
        
        if 'error' in results:
            print(f"❌ Ошибка бэктеста: {results['error']}")
            return False
        
        # Показываем результаты
        initial = results.get('initial_cash', 0)
        final = results.get('final_cash', 0)
        pnl = final - initial
        return_pct = (pnl / initial * 100) if initial > 0 else 0
        
        print(f"\n💰 РЕЗУЛЬТАТЫ:")
        print(f"   Начальный капитал: ${initial:,.2f}")
        print(f"   Финальный капитал: ${final:,.2f}")
        print(f"   P&L: ${pnl:,.2f} ({return_pct:+.2f}%)")
        
        trades = results.get('trades', {})
        total_trades = trades.get('total', {}).get('total', 0)
        print(f"   Всего сделок: {total_trades}")
        
        print("✅ Тест успешно завершен!")
        return True
        
    except Exception as e:
        print(f"❌ Ошибка бэктеста: {e}")
        return False

if __name__ == "__main__":
    success = test_finam_integration()
    sys.exit(0 if success else 1)