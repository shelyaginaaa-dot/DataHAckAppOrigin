#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from backtesting.text_to_strategy import text_to_strategy_json
from backtesting.json_strategy_engine import run_json_strategy

def test_strategy():
    print("🧪 ТЕСТ ИСПРАВЛЕННОЙ ЛОГИКИ БЭКТЕСТА")
    print("=" * 50)
    
    # Создаем стратегию
    print("📝 Создание стратегии...")
    strategy = text_to_strategy_json(
        'покупай когда rsi больше 30 а продавай когда меньше 10', 
        verbose=True
    )
    
    print('\n🚀 ЗАПУСК БЭКТЕСТА:')
    print(f"   Тикер: {strategy['symbol']}")
    print(f"   Таймфрейм: {strategy['timeframe']}")
    print(f"   Дни: {strategy['test_days']}")
    print(f"   Усреднение: {strategy.get('averaging', False)}")
    
    # Запускаем бэктест
    def progress_callback(msg):
        if "сделок:" in msg.lower() or "продажа" in msg.lower() or "покупка" in msg.lower():
            print(f"   {msg}")
    
    results = run_json_strategy(
        strategy_config=strategy,
        symbol=strategy['symbol'],
        timeframe=strategy['timeframe'],
        days=strategy['test_days'],
        initial_cash=10000,
        progress_callback=progress_callback
    )
    
    print(f'\n💰 РЕЗУЛЬТАТЫ:')
    print(f"   Начальный капитал: {results['initial_cash']:.2f}$")
    print(f"   Финальный капитал: {results['final_cash']:.2f}$")
    pnl = results['final_cash'] - results['initial_cash']
    print(f"   P&L: {pnl:.2f}$ ({pnl/results['initial_cash']*100:.2f}%)")
    
    trades_data = results.get('trades_data', [])
    buy_trades = [t for t in trades_data if t.get('type') == 'buy']
    sell_trades = [t for t in trades_data if t.get('type') == 'sell']
    
    print(f'\n📊 СДЕЛКИ:')
    print(f"   Всего сделок: {len(trades_data)}")
    print(f"   Покупок: {len(buy_trades)}")
    print(f"   Продаж: {len(sell_trades)}")
    
    if len(sell_trades) > len(buy_trades):
        print(f"   ⚠️ ВНИМАНИЕ: Продаж больше покупок! Возможен шорт!")
    
    print("=" * 50)

if __name__ == "__main__":
    test_strategy()