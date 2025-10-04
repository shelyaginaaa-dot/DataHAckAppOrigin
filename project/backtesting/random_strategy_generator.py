"""
Генератор случайных стратегий для массового тестирования
Создает 100+ различных комбинаций условий и проверяет их работу
"""

import random
import json
from typing import Dict, List, Any, Tuple
from json_strategy_engine import run_json_strategy
from precise_test_data import get_precise_data
from data_provider import get_data

class RandomStrategyGenerator:
    """Генератор случайных торговых стратегий"""
    
    def __init__(self):
        # Список всех доступных индикаторов
        self.indicators = [
            'rsi', 'sma', 'ema', 'volume', 'atr', 'bb_width', 'bb_upper', 'bb_lower',
            'macd', 'macd_signal', 'macd_hist', 'crossover', 'adx', 'volume_sma'
        ]
        
        # Операторы сравнения
        self.operators = ['<', '>', '<=', '>=', '==', '!=', 'crosses_up', 'crosses_down']
        
        # Периоды для индикаторов (учитываем ограничения по данным)
        self.periods = [5, 10, 14, 20]  # Убираем большие периоды
        
        # Значения для сравнения
        self.values = {
            'rsi': [20, 30, 50, 70, 80],
            'sma': [0.95, 1.0, 1.05, 1.1, 1.15],
            'ema': [0.95, 1.0, 1.05, 1.1, 1.15],
            'volume': [0.5, 1.0, 1.5, 2.0, 3.0],
            'atr': [0.01, 0.02, 0.03, 0.05, 0.1],
            'bb_width': [0.1, 0.2, 0.3, 0.4, 0.5],
            'bb_upper': [0.95, 1.0, 1.05, 1.1, 1.15],
            'bb_lower': [0.85, 0.9, 0.95, 1.0, 1.05],
            'macd': [-0.01, 0, 0.01, 0.02, 0.03],
            'macd_signal': [-0.01, 0, 0.01, 0.02, 0.03],
            'macd_hist': [-0.01, 0, 0.01, 0.02, 0.03],
            'crossover': [-1, 0, 1],
            'adx': [20, 30, 40, 50, 60],
            'volume_sma': [0.5, 1.0, 1.5, 2.0, 3.0]
        }
        
        # Типы данных для тестирования
        self.data_types = ['test', 'trending', 'volatile', 'rsi', 'ma_crossover', 'volume_filter']
        
        # Логические операторы
        self.logic_operators = ['AND', 'OR']
        
        # Действия
        self.actions = ['buy', 'sell']
        
        # Фильтры
        self.filters = ['volume', 'atr', 'bb_width', 'adx']
    
    def generate_random_condition(self) -> Dict[str, Any]:
        """Генерирует случайное условие"""
        indicator = random.choice(self.indicators)
        operator = random.choice(self.operators)
        period = random.choice(self.periods)
        
        # Выбираем значение в зависимости от индикатора
        if indicator in self.values:
            value = random.choice(self.values[indicator])
        else:
            value = random.uniform(0.5, 1.5)
        
        condition = {
            "indicator": indicator,
            "period": period,
            "operator": operator,
            "value": value
        }
        
        # Для crossover добавляем дополнительные параметры
        if indicator == 'crossover':
            condition['fast_period'] = random.choice([5, 10, 15])
            condition['slow_period'] = random.choice([20, 30, 50])
            condition['value'] = random.choice([-1, 1])
        
        return condition
    
    def generate_random_filters(self, num_filters: int = None) -> List[Dict[str, Any]]:
        """Генерирует случайные фильтры"""
        if num_filters is None:
            num_filters = random.randint(0, 2)
        
        filters = []
        for _ in range(num_filters):
            filter_indicator = random.choice(self.filters)
            filter_operator = random.choice(['<', '>', '<=', '>='])
            
            if filter_indicator == 'volume':
                filter_value = random.choice(['volume_sma', 'volume'])
                filter_period = random.choice([10, 20, 30])
            else:
                filter_value = random.uniform(0.5, 2.0)
                filter_period = random.choice([10, 20, 30])
            
            filter_condition = {
                "indicator": filter_indicator,
                "operator": filter_operator,
                "value": filter_value,
                "period": filter_period
            }
            filters.append(filter_condition)
        
        return filters
    
    def generate_random_rule(self, rule_id: str) -> Dict[str, Any]:
        """Генерирует случайное правило"""
        action = random.choice(self.actions)
        
        # Случайно выбираем тип правила: простое условие или сложная логика
        rule_type = random.choice(['simple', 'complex'])
        
        if rule_type == 'simple':
            # Простое правило с одним условием
            rule = {
                "id": rule_id,
                "action": action,
                "condition": self.generate_random_condition()
            }
        else:
            # Сложное правило с несколькими условиями
            num_conditions = random.randint(2, 3)
            conditions = [self.generate_random_condition() for _ in range(num_conditions)]
            logic = random.choice(self.logic_operators)
            
            rule = {
                "id": rule_id,
                "action": action,
                "logic": logic,
                "conditions": conditions
            }
        
        # Добавляем фильтры с вероятностью 30%
        if random.random() < 0.3:
            rule['filters'] = self.generate_random_filters()
        
        return rule
    
    def generate_random_strategy(self, strategy_id: int) -> Dict[str, Any]:
        """Генерирует случайную стратегию"""
        # Количество правил в стратегии
        num_rules = random.randint(2, 4)
        
        strategy = {
            "strategy": {
                "name": f"Random Strategy #{strategy_id}",
                "description": f"Случайно сгенерированная стратегия #{strategy_id}"
            },
            "rules": []
        }
        
        # Генерируем правила
        for i in range(num_rules):
            rule_id = f"rule_{i+1}"
            rule = self.generate_random_rule(rule_id)
            strategy["rules"].append(rule)
        
        return strategy
    
    def generate_test_suite(self, num_strategies: int = 100) -> List[Dict[str, Any]]:
        """Генерирует набор тестовых стратегий"""
        strategies = []
        
        for i in range(num_strategies):
            strategy = self.generate_random_strategy(i + 1)
            strategies.append(strategy)
        
        return strategies
    
    def test_strategy(self, strategy: Dict[str, Any], data_type: str = None) -> Dict[str, Any]:
        """Тестирует одну стратегию"""
        if data_type is None:
            data_type = random.choice(self.data_types)
        
        try:
            # Получаем данные (увеличиваем количество баров для стабильности)
            if data_type in ['rsi', 'ma_crossover', 'volume_filter']:
                data = get_precise_data(data_type, days=100)  # Увеличиваем до 100 дней
            else:
                data = get_data(data_type, days=100)  # Увеличиваем до 100 дней
            
            # Запускаем стратегию
            strategy_json = json.dumps(strategy)
            results = run_json_strategy(strategy_json, data=data, initial_cash=10000)
            
            # Определяем успешность
            trades = results.get('trades', {}).get('total', {}).get('total', 0)
            success = trades > 0
            
            return {
                'strategy_id': strategy['strategy']['name'],
                'data_type': data_type,
                'success': success,
                'trades': trades,
                'return': results.get('total_return', 0),
                'error': None
            }
            
        except Exception as e:
            return {
                'strategy_id': strategy['strategy']['name'],
                'data_type': data_type,
                'success': False,
                'trades': 0,
                'return': 0,
                'error': str(e)
            }
    
    def run_mass_test(self, num_strategies: int = 100) -> Dict[str, Any]:
        """Запускает массовое тестирование"""
        print(f"🚀 ЗАПУСК МАССОВОГО ТЕСТИРОВАНИЯ {num_strategies} СТРАТЕГИЙ")
        print("=" * 60)
        
        # Генерируем стратегии
        strategies = self.generate_test_suite(num_strategies)
        
        # Тестируем каждую стратегию
        results = []
        successful_tests = 0
        total_trades = 0
        errors = []
        
        for i, strategy in enumerate(strategies):
            if (i + 1) % 10 == 0:
                print(f"📊 Обработано стратегий: {i + 1}/{num_strategies}")
            
            # Тестируем на случайном типе данных
            data_type = random.choice(self.data_types)
            result = self.test_strategy(strategy, data_type)
            results.append(result)
            
            if result['success']:
                successful_tests += 1
                total_trades += result['trades']
            else:
                if result['error']:
                    errors.append(f"{result['strategy_id']}: {result['error']}")
        
        # Статистика
        success_rate = (successful_tests / num_strategies) * 100
        avg_trades = total_trades / max(successful_tests, 1)
        
        print(f"\n📈 РЕЗУЛЬТАТЫ МАССОВОГО ТЕСТИРОВАНИЯ:")
        print(f"Всего стратегий: {num_strategies}")
        print(f"Успешных: {successful_tests}")
        print(f"Процент успеха: {success_rate:.1f}%")
        print(f"Общее количество сделок: {total_trades}")
        print(f"Среднее сделок на успешную стратегию: {avg_trades:.1f}")
        
        if errors:
            print(f"\n❌ ОШИБКИ ({len(errors)}):")
            for error in errors[:10]:  # Показываем первые 10 ошибок
                print(f"  - {error}")
            if len(errors) > 10:
                print(f"  ... и еще {len(errors) - 10} ошибок")
        
        return {
            'total_strategies': num_strategies,
            'successful_tests': successful_tests,
            'success_rate': success_rate,
            'total_trades': total_trades,
            'avg_trades': avg_trades,
            'errors': errors,
            'results': results
        }

# Глобальный генератор
random_generator = RandomStrategyGenerator()

def run_mass_testing(num_strategies: int = 100):
    """Запускает массовое тестирование"""
    return random_generator.run_mass_test(num_strategies)

if __name__ == "__main__":
    try:
        # Запускаем тестирование 100 стратегий
        results = run_mass_testing(100)
        
        print(f"\n✅ Массовое тестирование завершено!")
        print(f"Успешных стратегий: {results['successful_tests']}/{results['total_strategies']}")
        print(f"Процент успеха: {results['success_rate']:.1f}%")
        
    except Exception as e:
        print(f"❌ Ошибка при массовом тестировании: {e}")
        import traceback
        traceback.print_exc()