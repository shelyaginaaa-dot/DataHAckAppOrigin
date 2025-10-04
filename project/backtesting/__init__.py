"""
Модуль бэктестинга LLM-стратегий
Позволяет тестировать торговые стратегии, описанные на естественном языке
"""

from .json_strategy_engine import JSONStrategyEngine, run_json_strategy
from .data_provider import DataProvider, get_data
from .precise_test_data import PreciseDataGenerator, get_precise_data

__all__ = [
    'JSONStrategyEngine', 
    'run_json_strategy',
    'DataProvider', 
    'get_data', 
    'PreciseDataGenerator',
    'get_precise_data'
]