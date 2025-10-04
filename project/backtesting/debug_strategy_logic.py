"""
Отладка логики стратегии - показываем, когда условия выполняются
"""

import json
import backtrader as bt
import pandas as pd
from precise_test_data import get_precise_data

class DebugStrategy(bt.Strategy):
    def __init__(self):
        self.rsi = bt.indicators.RSI(self.data.close, period=14)
        self.initial_buy_done = False
        self.averaging_count = 0
        self.max_averaging = 2
        self.trade_count = 0
        
    def next(self):
        current_price = self.data.close[0]
        rsi_value = self.rsi[0] if not pd.isna(self.rsi[0]) else 0
        position = self.getposition()
        
        print(f"Бар {len(self.data)}: Цена={current_price:.2f}, RSI={rsi_value:.2f}, Позиция={position.size}")
        
        # Проверяем условия покупки
        if rsi_value < 30 and not position:
            print(f"  🟢 УСЛОВИЕ ПОКУПКИ ВЫПОЛНЕНО! RSI={rsi_value:.2f} < 30")
            self.buy()
            self.initial_buy_done = True
            self.averaging_count = 0
            self.trade_count += 1
            print(f"  ✅ ПОКУПКА #{self.trade_count}")
        elif rsi_value < 30 and position and self.averaging_count < self.max_averaging:
            print(f"  🔄 УСЛОВИЕ УСРЕДНЕНИЯ ВЫПОЛНЕНО! RSI={rsi_value:.2f} < 30")
            self.buy()
            self.averaging_count += 1
            print(f"  ✅ УСРЕДНЕНИЕ #{self.averaging_count}")
        
        # Проверяем условия продажи
        if rsi_value > 70 and position:
            print(f"  🔴 УСЛОВИЕ ПРОДАЖИ ВЫПОЛНЕНО! RSI={rsi_value:.2f} > 70")
            self.sell()
            self.initial_buy_done = False
            self.averaging_count = 0
            print(f"  ✅ ПРОДАЖА #{self.trade_count}")

def debug_simple_strategy():
    """Отлаживает простую RSI стратегию"""
    
    print("🔍 ОТЛАДКА ПРОСТОЙ RSI СТРАТЕГИИ")
    print("=" * 50)
    
    # Получаем данные
    data = get_precise_data("rsi", days=100)
    print(f"📊 Данных: {len(data)} баров")
    
    # Создаем движок
    cerebro = bt.Cerebro()
    data_feed = bt.feeds.PandasData(
        dataname=data,
        datetime=None,
        open='Open',
        high='High',
        low='Low', 
        close='Close',
        volume='Volume'
    )
    cerebro.adddata(data_feed)
    cerebro.addstrategy(DebugStrategy)
    cerebro.broker.setcash(10000)
    cerebro.broker.setcommission(commission=0.001)
    
    print(f"💰 Начальный капитал: ${cerebro.broker.getvalue():.2f}")
    print("\n🚀 ЗАПУСК ОТЛАДКИ:")
    print("-" * 50)
    
    # Запускаем
    results = cerebro.run()
    
    print("-" * 50)
    print(f"💰 Финальный капитал: ${cerebro.broker.getvalue():.2f}")
    
    # Анализируем результаты
    strategy_result = results[0]
    print(f"📊 Сделок: {strategy_result.trade_count}")
    
    if strategy_result.trade_count > 0:
        print("✅ СТРАТЕГИЯ СРАБОТАЛА!")
    else:
        print("❌ СТРАТЕГИЯ НЕ СРАБОТАЛА")

if __name__ == "__main__":
    debug_simple_strategy()