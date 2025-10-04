"""
Генератор точных тестовых данных
Создает данные, которые точно сработают для проверки стратегий
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, Any, List

class PreciseDataGenerator:
    """Генератор точных тестовых данных для тестирования стратегий"""
    
    def __init__(self):
        self.base_price = 100
        self.volume_base = 1000000
    
    def generate_rsi_test_data(self, days: int = 100) -> pd.DataFrame:
        """Генерирует данные для тестирования RSI стратегии"""
        dates = pd.date_range(start=datetime.now() - timedelta(days=days), 
                             end=datetime.now(), freq='D')
        
        # Создаем паттерн: RSI падает до 25, потом поднимается до 75
        prices = []
        volumes = []
        
        # Фаза 1: Падение цены (RSI < 30)
        for i in range(15):
            price = self.base_price * (1 - i * 0.02)  # Падение на 2% каждый день
            prices.append(price)
            volumes.append(self.volume_base + np.random.randint(-100000, 200000))
        
        # Фаза 2: Стабилизация (RSI 30-70)
        for i in range(10):
            price = prices[-1] * (1 + np.random.normal(0, 0.01))
            prices.append(price)
            volumes.append(self.volume_base + np.random.randint(-100000, 200000))
        
        # Фаза 3: Рост (RSI > 70) - более агрессивный рост для экстремальных RSI
        for i in range(15):
            price = prices[-1] * (1 + i * 0.05)  # Рост на 5% каждый день для RSI > 80
            prices.append(price)
            volumes.append(self.volume_base + np.random.randint(-100000, 200000))
        
        # Фаза 4: Стабилизация
        for i in range(days - 40):
            price = prices[-1] * (1 + np.random.normal(0, 0.01))
            prices.append(price)
            volumes.append(self.volume_base + np.random.randint(-100000, 200000))
        
        # Создаем OHLCV данные
        data = pd.DataFrame({
            'Open': prices,
            'High': [p * (1 + abs(np.random.normal(0, 0.01))) for p in prices],
            'Low': [p * (1 - abs(np.random.normal(0, 0.01))) for p in prices],
            'Close': prices,
            'Volume': volumes
        }, index=dates[:len(prices)])
        
        print(f"✅ Создано {len(data)} баров для RSI тестирования")
        print(f"   Цена начала: {data['Close'].iloc[0]:.2f}")
        print(f"   Цена минимума: {data['Close'].min():.2f}")
        print(f"   Цена максимума: {data['Close'].max():.2f}")
        print(f"   Цена конца: {data['Close'].iloc[-1]:.2f}")
        
        return data
    
    def generate_ma_crossover_data(self, days: int = 100) -> pd.DataFrame:
        """Генерирует данные для тестирования MA crossover стратегии"""
        dates = pd.date_range(start=datetime.now() - timedelta(days=days), 
                             end=datetime.now(), freq='D')
        
        prices = []
        volumes = []
        
        # Фаза 1: Падение (MA10 < MA30)
        for i in range(20):
            price = self.base_price * (1 - i * 0.01)
            prices.append(price)
            volumes.append(self.volume_base + np.random.randint(-100000, 200000))
        
        # Фаза 2: Пересечение вверх (MA10 > MA30)
        for i in range(10):
            price = prices[-1] * (1 + i * 0.02)  # Резкий рост
            prices.append(price)
            volumes.append(self.volume_base + np.random.randint(-100000, 200000))
        
        # Фаза 3: Пересечение вниз (MA10 < MA30)
        for i in range(10):
            price = prices[-1] * (1 - i * 0.015)  # Резкое падение
            prices.append(price)
            volumes.append(self.volume_base + np.random.randint(-100000, 200000))
        
        # Фаза 4: Стабилизация
        for i in range(days - 40):
            price = prices[-1] * (1 + np.random.normal(0, 0.01))
            prices.append(price)
            volumes.append(self.volume_base + np.random.randint(-100000, 200000))
        
        data = pd.DataFrame({
            'Open': prices,
            'High': [p * (1 + abs(np.random.normal(0, 0.01))) for p in prices],
            'Low': [p * (1 - abs(np.random.normal(0, 0.01))) for p in prices],
            'Close': prices,
            'Volume': volumes
        }, index=dates[:len(prices)])
        
        print(f"✅ Создано {len(data)} баров для MA crossover тестирования")
        print(f"   Цена начала: {data['Close'].iloc[0]:.2f}")
        print(f"   Цена минимума: {data['Close'].min():.2f}")
        print(f"   Цена максимума: {data['Close'].max():.2f}")
        print(f"   Цена конца: {data['Close'].iloc[-1]:.2f}")
        
        return data
    
    def generate_volume_filter_data(self, days: int = 100) -> pd.DataFrame:
        """Генерирует данные для тестирования фильтра по объему"""
        dates = pd.date_range(start=datetime.now() - timedelta(days=days), 
                             end=datetime.now(), freq='D')
        
        prices = []
        volumes = []
        
        # Фаза 1: Низкий объем + RSI < 30 (не должно сработать)
        for i in range(15):
            price = self.base_price * (1 - i * 0.02)
            prices.append(price)
            volumes.append(self.volume_base // 2)  # Низкий объем
        
        # Фаза 2: Высокий объем + RSI < 30 (должно сработать)
        for i in range(10):
            price = prices[-1] * (1 - i * 0.01)
            prices.append(price)
            volumes.append(self.volume_base * 2)  # Высокий объем
        
        # Фаза 3: RSI > 70 (выход)
        for i in range(15):
            price = prices[-1] * (1 + i * 0.03)
            prices.append(price)
            volumes.append(self.volume_base + np.random.randint(-100000, 200000))
        
        # Фаза 4: Стабилизация
        for i in range(days - 40):
            price = prices[-1] * (1 + np.random.normal(0, 0.01))
            prices.append(price)
            volumes.append(self.volume_base + np.random.randint(-100000, 200000))
        
        data = pd.DataFrame({
            'Open': prices,
            'High': [p * (1 + abs(np.random.normal(0, 0.01))) for p in prices],
            'Low': [p * (1 - abs(np.random.normal(0, 0.01))) for p in prices],
            'Close': prices,
            'Volume': volumes
        }, index=dates[:len(prices)])
        
        print(f"✅ Создано {len(data)} баров для тестирования фильтра по объему")
        print(f"   Средний объем: {data['Volume'].mean():.0f}")
        print(f"   Минимальный объем: {data['Volume'].min():.0f}")
        print(f"   Максимальный объем: {data['Volume'].max():.0f}")
        
        return data
    
    def generate_or_conditions_data(self, days: int = 100) -> pd.DataFrame:
        """Генерирует данные для тестирования логики ИЛИ"""
        dates = pd.date_range(start=datetime.now() - timedelta(days=days), 
                             end=datetime.now(), freq='D')
        
        prices = []
        volumes = []
        
        # Фаза 1: RSI < 30 (первое условие ИЛИ)
        for i in range(10):
            price = self.base_price * (1 - i * 0.02)
            prices.append(price)
            volumes.append(self.volume_base + np.random.randint(-100000, 200000))
        
        # Фаза 2: Стабилизация
        for i in range(10):
            price = prices[-1] * (1 + np.random.normal(0, 0.01))
            prices.append(price)
            volumes.append(self.volume_base + np.random.randint(-100000, 200000))
        
        # Фаза 3: MA crossover (второе условие ИЛИ)
        for i in range(10):
            price = prices[-1] * (1 + i * 0.02)  # Резкий рост для MA crossover
            prices.append(price)
            volumes.append(self.volume_base + np.random.randint(-100000, 200000))
        
        # Фаза 4: RSI > 70 (выход)
        for i in range(10):
            price = prices[-1] * (1 + i * 0.03)
            prices.append(price)
            volumes.append(self.volume_base + np.random.randint(-100000, 200000))
        
        # Фаза 5: Стабилизация
        for i in range(days - 40):
            price = prices[-1] * (1 + np.random.normal(0, 0.01))
            prices.append(price)
            volumes.append(self.volume_base + np.random.randint(-100000, 200000))
        
        data = pd.DataFrame({
            'Open': prices,
            'High': [p * (1 + abs(np.random.normal(0, 0.01))) for p in prices],
            'Low': [p * (1 - abs(np.random.normal(0, 0.01))) for p in prices],
            'Close': prices,
            'Volume': volumes
        }, index=dates[:len(prices)])
        
        print(f"✅ Создано {len(data)} баров для тестирования логики ИЛИ")
        print(f"   Цена начала: {data['Close'].iloc[0]:.2f}")
        print(f"   Цена минимума: {data['Close'].min():.2f}")
        print(f"   Цена максимума: {data['Close'].max():.2f}")
        print(f"   Цена конца: {data['Close'].iloc[-1]:.2f}")
        
        return data
    
    def generate_and_conditions_data(self, days: int = 100) -> pd.DataFrame:
        """Генерирует данные для тестирования логики И"""
        dates = pd.date_range(start=datetime.now() - timedelta(days=days), 
                             end=datetime.now(), freq='D')
        
        prices = []
        volumes = []
        
        # Фаза 1: RSI < 30, но НЕ MA crossover (не должно сработать)
        for i in range(15):
            price = self.base_price * (1 - i * 0.02)
            prices.append(price)
            volumes.append(self.volume_base + np.random.randint(-100000, 200000))
        
        # Фаза 2: RSI < 30 И MA crossover (должно сработать)
        for i in range(10):
            price = prices[-1] * (1 + i * 0.02)  # Рост для MA crossover
            prices.append(price)
            volumes.append(self.volume_base + np.random.randint(-100000, 200000))
        
        # Фаза 3: RSI > 70 (выход)
        for i in range(15):
            price = prices[-1] * (1 + i * 0.03)
            prices.append(price)
            volumes.append(self.volume_base + np.random.randint(-100000, 200000))
        
        # Фаза 4: Стабилизация
        for i in range(days - 40):
            price = prices[-1] * (1 + np.random.normal(0, 0.01))
            prices.append(price)
            volumes.append(self.volume_base + np.random.randint(-100000, 200000))
        
        data = pd.DataFrame({
            'Open': prices,
            'High': [p * (1 + abs(np.random.normal(0, 0.01))) for p in prices],
            'Low': [p * (1 - abs(np.random.normal(0, 0.01))) for p in prices],
            'Close': prices,
            'Volume': volumes
        }, index=dates[:len(prices)])
        
        print(f"✅ Создано {len(data)} баров для тестирования логики И")
        print(f"   Цена начала: {data['Close'].iloc[0]:.2f}")
        print(f"   Цена минимума: {data['Close'].min():.2f}")
        print(f"   Цена максимума: {data['Close'].max():.2f}")
        print(f"   Цена конца: {data['Close'].iloc[-1]:.2f}")
        
        return data

# Глобальный генератор
precise_generator = PreciseDataGenerator()

def get_precise_data(data_type: str, days: int = 100) -> pd.DataFrame:
    """Получает точные тестовые данные"""
    
    if data_type == "rsi":
        return precise_generator.generate_rsi_test_data(days)
    elif data_type == "ma_crossover":
        return precise_generator.generate_ma_crossover_data(days)
    elif data_type == "volume_filter":
        return precise_generator.generate_volume_filter_data(days)
    elif data_type == "or_conditions":
        return precise_generator.generate_or_conditions_data(days)
    elif data_type == "and_conditions":
        return precise_generator.generate_and_conditions_data(days)
    else:
        print(f"❌ Неизвестный тип данных: {data_type}")
        return precise_generator.generate_rsi_test_data(days)

if __name__ == "__main__":
    # Тестирование генератора
    print("🧪 ТЕСТИРОВАНИЕ ГЕНЕРАТОРА ТОЧНЫХ ДАННЫХ")
    print("=" * 50)
    
    # Тест 1: RSI данные
    print("\n1. RSI тестовые данные:")
    rsi_data = get_precise_data("rsi", 30)
    
    # Тест 2: MA Crossover данные
    print("\n2. MA Crossover тестовые данные:")
    ma_data = get_precise_data("ma_crossover", 30)
    
    # Тест 3: Volume Filter данные
    print("\n3. Volume Filter тестовые данные:")
    volume_data = get_precise_data("volume_filter", 30)
    
    # Тест 4: OR Conditions данные
    print("\n4. OR Conditions тестовые данные:")
    or_data = get_precise_data("or_conditions", 30)
    
    # Тест 5: AND Conditions данные
    print("\n5. AND Conditions тестовые данные:")
    and_data = get_precise_data("and_conditions", 30)
    
    print("\n✅ Все тестовые данные созданы успешно!")