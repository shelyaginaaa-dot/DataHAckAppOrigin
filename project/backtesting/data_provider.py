"""
Провайдер данных для бэктестинга
Поддерживает различные источники данных: файлы, API, генерация
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List
import yfinance as yf

class DataProvider:
    """Провайдер данных для бэктестинга"""
    
    def __init__(self):
        self.cache = {}  # Кэш для данных
    
    def get_yahoo_data(self, symbol: str, start_date: str, end_date: str, 
                      period_days: int = None) -> pd.DataFrame:
        """Загружает данные с Yahoo Finance"""
        try:
            if period_days:
                end_date = datetime.now()
                start_date = end_date - timedelta(days=period_days)
            
            data = yf.download(symbol, start=start_date, end=end_date, progress=False)
            
            if data.empty:
                print(f"⚠️  Нет данных для {symbol}")
                return self.create_test_data(100)
            
            # Приводим к нужному формату
            data = data.dropna()
            data.columns = ['Open', 'High', 'Low', 'Close', 'Adj Close', 'Volume']
            
            print(f"✅ Загружено {len(data)} баров для {symbol}")
            return data
            
        except Exception as e:
            print(f"❌ Ошибка загрузки данных: {e}")
            return self.create_test_data(100)
    
    def get_csv_data(self, file_path: str) -> pd.DataFrame:
        """Загружает данные из CSV файла"""
        try:
            data = pd.read_csv(file_path, index_col=0, parse_dates=True)
            
            # Проверяем формат
            required_columns = ['Open', 'High', 'Low', 'Close', 'Volume']
            if not all(col in data.columns for col in required_columns):
                print(f"❌ Файл должен содержать колонки: {required_columns}")
                return self.create_test_data(100)
            
            print(f"✅ Загружено {len(data)} баров из {file_path}")
            return data
            
        except Exception as e:
            print(f"❌ Ошибка загрузки файла: {e}")
            return self.create_test_data(100)
    
    def create_test_data(self, days: int = 100, symbol: str = "TEST") -> pd.DataFrame:
        """Создает тестовые данные"""
        dates = pd.date_range(start=datetime.now() - timedelta(days=days), 
                             end=datetime.now(), freq='D')
        
        # Генерируем реалистичные цены
        np.random.seed(42)
        base_price = 100
        returns = np.random.normal(0.001, 0.02, len(dates))
        prices = [base_price]
        
        for ret in returns[1:]:
            prices.append(prices[-1] * (1 + ret))
        
        # Создаем OHLCV данные
        data = pd.DataFrame({
            'Open': prices,
            'High': [p * (1 + abs(np.random.normal(0, 0.01))) for p in prices],
            'Low': [p * (1 - abs(np.random.normal(0, 0.01))) for p in prices],
            'Close': prices,
            'Volume': np.random.randint(1000000, 5000000, len(dates))
        }, index=dates)
        
        print(f"✅ Создано {len(data)} тестовых баров")
        return data
    
    def create_trending_data(self, days: int = 100, trend: str = "up") -> pd.DataFrame:
        """Создает данные с трендом"""
        dates = pd.date_range(start=datetime.now() - timedelta(days=days), 
                             end=datetime.now(), freq='D')
        
        np.random.seed(42)
        base_price = 100
        
        if trend == "up":
            trend_factor = 0.002
        elif trend == "down":
            trend_factor = -0.002
        else:
            trend_factor = 0
        
        returns = np.random.normal(trend_factor, 0.02, len(dates))
        prices = [base_price]
        
        for ret in returns[1:]:
            prices.append(prices[-1] * (1 + ret))
        
        data = pd.DataFrame({
            'Open': prices,
            'High': [p * (1 + abs(np.random.normal(0, 0.01))) for p in prices],
            'Low': [p * (1 - abs(np.random.normal(0, 0.01))) for p in prices],
            'Close': prices,
            'Volume': np.random.randint(1000000, 5000000, len(dates))
        }, index=dates)
        
        print(f"✅ Создано {len(data)} баров с трендом {trend}")
        return data
    
    def create_volatile_data(self, days: int = 100, volatility: float = 0.05) -> pd.DataFrame:
        """Создает волатильные данные"""
        dates = pd.date_range(start=datetime.now() - timedelta(days=days), 
                             end=datetime.now(), freq='D')
        
        np.random.seed(42)
        base_price = 100
        returns = np.random.normal(0.001, volatility, len(dates))
        prices = [base_price]
        
        for ret in returns[1:]:
            prices.append(prices[-1] * (1 + ret))
        
        data = pd.DataFrame({
            'Open': prices,
            'High': [p * (1 + abs(np.random.normal(0, 0.01))) for p in prices],
            'Low': [p * (1 - abs(np.random.normal(0, 0.01))) for p in prices],
            'Close': prices,
            'Volume': np.random.randint(1000000, 5000000, len(dates))
        }, index=dates)
        
        print(f"✅ Создано {len(data)} волатильных баров (σ={volatility})")
        return data
    
    def get_cached_data(self, key: str) -> Optional[pd.DataFrame]:
        """Получает данные из кэша"""
        return self.cache.get(key)
    
    def cache_data(self, key: str, data: pd.DataFrame):
        """Сохраняет данные в кэш"""
        self.cache[key] = data
        print(f"💾 Данные сохранены в кэш: {key}")
    
    def validate_data(self, data: pd.DataFrame) -> bool:
        """Проверяет корректность данных"""
        required_columns = ['Open', 'High', 'Low', 'Close', 'Volume']
        
        if not all(col in data.columns for col in required_columns):
            print(f"❌ Отсутствуют колонки: {required_columns}")
            return False
        
        if data.empty:
            print("❌ Данные пустые")
            return False
        
        if data.isnull().any().any():
            print("❌ Есть пропущенные значения")
            return False
        
        print("✅ Данные корректны")
        return True

# Глобальный провайдер данных
data_provider = DataProvider()

def get_data(source: str, **kwargs) -> pd.DataFrame:
    """Универсальная функция для получения данных"""
    
    # Устанавливаем минимальное количество дней для стабильности
    if 'days' not in kwargs:
        kwargs['days'] = 100
    
    if source == "yahoo":
        return data_provider.get_yahoo_data(**kwargs)
    elif source == "csv":
        return data_provider.get_csv_data(**kwargs)
    elif source == "test":
        return data_provider.create_test_data(**kwargs)
    elif source == "trending":
        return data_provider.create_trending_data(**kwargs)
    elif source == "volatile":
        return data_provider.create_volatile_data(**kwargs)
    else:
        print(f"❌ Неизвестный источник данных: {source}")
        return data_provider.create_test_data(100)

if __name__ == "__main__":
    # Тестирование провайдера данных
    print("🧪 ТЕСТИРОВАНИЕ ПРОВАЙДЕРА ДАННЫХ")
    print("=" * 50)
    
    # Тест 1: Тестовые данные
    print("\n1. Тестовые данные:")
    test_data = get_data("test", days=50)
    print(f"Размер: {test_data.shape}")
    print(f"Колонки: {list(test_data.columns)}")
    
    # Тест 2: Данные с трендом
    print("\n2. Данные с восходящим трендом:")
    trend_data = get_data("trending", days=50, trend="up")
    print(f"Размер: {trend_data.shape}")
    print(f"Первая цена: {trend_data['Close'].iloc[0]:.2f}")
    print(f"Последняя цена: {trend_data['Close'].iloc[-1]:.2f}")
    
    # Тест 3: Волатильные данные
    print("\n3. Волатильные данные:")
    volatile_data = get_data("volatile", days=50, volatility=0.1)
    print(f"Размер: {volatile_data.shape}")
    print(f"Стандартное отклонение: {volatile_data['Close'].pct_change().std():.4f}")
    
    print("\n✅ Тестирование завершено!")