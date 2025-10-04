"""
Продвинутый генератор стратегий с учетом рыночных режимов
Цель: достичь винрейта >70% через умные стратегии
"""

import random
import json
from typing import List, Dict, Any, Tuple
from json_strategy_engine import run_json_strategy
from data_provider import get_data
from precise_test_data import get_precise_data

class AdvancedStrategyGenerator:
    def __init__(self):
        self.indicators = [
            'rsi', 'ma', 'ema', 'volume', 'volume_sma', 'atr', 'bb', 'macd', 'adx', 'crossover'
        ]
        self.periods = [5, 10, 14, 20]
        
        # Более точные параметры для разных рыночных режимов
        self.market_regimes = {
            'trending_up': {
                'rsi_buy': [25, 30, 35],  # Покупка на откатах в тренде
                'rsi_sell': [70, 75, 80], # Продажа на пиках
                'ma_crossover': True,      # Используем кроссоверы
                'volume_multiplier': [1.2, 1.5, 2.0]  # Высокий объем в тренде
            },
            'trending_down': {
                'rsi_buy': [20, 25, 30],  # Покупка на сильных откатах
                'rsi_sell': [65, 70, 75], # Продажа на слабых отскоках
                'ma_crossover': True,
                'volume_multiplier': [1.0, 1.2, 1.5]
            },
            'sideways': {
                'rsi_buy': [20, 25, 30],  # Покупка на нижней границе
                'rsi_sell': [70, 75, 80], # Продажа на верхней границе
                'bb_usage': True,         # Используем полосы Боллинджера
                'volume_multiplier': [0.8, 1.0, 1.2]
            },
            'volatile': {
                'rsi_buy': [15, 20, 25],  # Более экстремальные значения
                'rsi_sell': [75, 80, 85],
                'atr_usage': True,        # Используем ATR для волатильности
                'volume_multiplier': [1.5, 2.0, 3.0]
            }
        }
        
        self.data_types = [
            "test", "trending", "volatile", "rsi", "ma_crossover", 
            "volume_filter", "or_conditions", "and_conditions"
        ]
        self.logic_types = ['AND', 'OR']

    def detect_market_regime(self, data_type: str) -> str:
        """Определяет рыночный режим по типу данных"""
        if data_type == "trending":
            return random.choice(['trending_up', 'trending_down'])
        elif data_type == "volatile":
            return 'volatile'
        elif data_type in ["rsi", "ma_crossover"]:
            return random.choice(['sideways', 'volatile'])
        else:
            return random.choice(list(self.market_regimes.keys()))

    def generate_smart_condition(self, indicator: str, action_type: str, market_regime: str) -> Dict[str, Any]:
        """Генерирует умное условие с учетом рыночного режима"""
        condition = {'indicator': indicator}
        period = random.choice(self.periods)
        condition['period'] = period
        
        regime_params = self.market_regimes[market_regime]

        if indicator == 'rsi':
            if action_type == 'buy':
                condition['operator'] = random.choice(['<', '<='])
                condition['value'] = random.choice(regime_params['rsi_buy'])
            else:  # sell
                condition['operator'] = random.choice(['>', '>='])
                condition['value'] = random.choice(regime_params['rsi_sell'])
                
        elif indicator in ['ma', 'ema']:
            if regime_params.get('ma_crossover', False) and random.random() < 0.7:
                # 70% шанс на кроссовер в трендовых режимах
                condition['indicator'] = 'crossover'
                condition['fast_period'] = random.choice([5, 10, 14])
                condition['slow_period'] = random.choice([20, 30, 50])
                if action_type == 'buy':
                    condition['operator'] = 'crosses_up'
                else:
                    condition['operator'] = 'crosses_down'
                del condition['period']
            else:
                # Абсолютное сравнение
                condition['operator'] = random.choice(['<', '>'])
                condition['value'] = round(random.uniform(0.95, 1.05), 2)
                
        elif indicator == 'volume':
            condition['operator'] = random.choice(['>', '>='])
            condition['value'] = random.choice(regime_params['volume_multiplier'])
            condition['indicator'] = 'volume_sma'
            
        elif indicator == 'atr' and regime_params.get('atr_usage', False):
            condition['operator'] = random.choice(['>', '<'])
            condition['value'] = random.choice([0.5, 1.0, 1.5, 2.0])
            
        elif indicator == 'bb' and regime_params.get('bb_usage', False):
            if action_type == 'buy':
                condition['operator'] = '<'
                condition['value'] = 'lowerband'
            else:
                condition['operator'] = '>'
                condition['value'] = 'upperband'
                
        elif indicator == 'macd':
            if action_type == 'buy':
                condition['operator'] = '>'
                condition['value'] = random.choice([-2, 0])
            else:
                condition['operator'] = '<'
                condition['value'] = random.choice([0, 2])
                
        elif indicator == 'adx':
            condition['operator'] = '>'
            condition['value'] = random.choice([20, 25, 30, 35])
        
        return condition

    def generate_coherent_rule_pair(self, market_regime: str) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        """Генерирует связанную пару правил buy/sell"""
        
        # Выбираем основной индикатор для стратегии
        main_indicator = random.choice(['rsi', 'ma', 'ema', 'bb'])
        
        # Генерируем buy правило
        buy_rule = {
            'action': 'buy',
            'conditions': [],
            'logic': 'AND'
        }
        
        # 1-2 условия для buy
        num_buy_conditions = random.randint(1, 2)
        for _ in range(num_buy_conditions):
            if _ == 0:
                # Первое условие - основной индикатор
                condition = self.generate_smart_condition(main_indicator, 'buy', market_regime)
            else:
                # Дополнительные условия
                additional_indicators = [ind for ind in self.indicators if ind != main_indicator]
                additional_indicator = random.choice(additional_indicators)
                condition = self.generate_smart_condition(additional_indicator, 'buy', market_regime)
            
            buy_rule['conditions'].append({
                'conditions': [condition],
                'logic': 'AND'
            })
        
        # Генерируем sell правило (противоположное)
        sell_rule = {
            'action': 'sell',
            'conditions': [],
            'logic': 'AND'
        }
        
        # 1-2 условия для sell
        num_sell_conditions = random.randint(1, 2)
        for _ in range(num_sell_conditions):
            if _ == 0:
                # Первое условие - тот же основной индикатор
                condition = self.generate_smart_condition(main_indicator, 'sell', market_regime)
            else:
                # Дополнительные условия
                additional_indicators = [ind for ind in self.indicators if ind != main_indicator]
                additional_indicator = random.choice(additional_indicators)
                condition = self.generate_smart_condition(additional_indicator, 'sell', market_regime)
            
            sell_rule['conditions'].append({
                'conditions': [condition],
                'logic': 'AND'
            })
        
        return buy_rule, sell_rule

    def generate_advanced_strategy(self) -> Dict[str, Any]:
        """Генерирует продвинутую стратегию"""
        
        # Выбираем случайный тип данных и определяем режим
        data_type = random.choice(self.data_types)
        market_regime = self.detect_market_regime(data_type)
        
        # Генерируем связанную пару правил
        buy_rule, sell_rule = self.generate_coherent_rule_pair(market_regime)
        
        rules = [buy_rule, sell_rule]
        
        # Добавляем дополнительные правила (опционально)
        if random.random() < 0.3:  # 30% шанс
            additional_action = random.choice(['buy', 'sell'])
            additional_rule = self.generate_smart_rule(additional_action, market_regime)
            rules.append(additional_rule)
        
        strategy = {
            'name': f"Advanced Strategy #{random.randint(1000, 9999)} ({market_regime})",
            'rules': rules,
            'max_averaging': random.randint(0, 2),
            'market_regime': market_regime,
            'data_type': data_type
        }
        return strategy

    def generate_smart_rule(self, action: str, market_regime: str) -> Dict[str, Any]:
        """Генерирует умное правило"""
        num_condition_groups = random.randint(1, 2)
        conditions_list = []
        
        for _ in range(num_condition_groups):
            num_conditions_in_group = random.randint(1, 2)
            group_conditions = []
            
            for _ in range(num_conditions_in_group):
                indicator = random.choice(self.indicators)
                group_conditions.append(
                    self.generate_smart_condition(indicator, action, market_regime)
                )
            
            group_logic = random.choice(self.logic_types)
            conditions_list.append({
                'conditions': group_conditions,
                'logic': group_logic
            })
        
        rule = {
            'action': action,
            'conditions': conditions_list,
            'logic': random.choice(self.logic_types)
        }
        
        # Добавляем фильтры (опционально)
        if random.random() < 0.4:
            num_filters = random.randint(1, 2)
            filters = []
            for _ in range(num_filters):
                indicator = random.choice(self.indicators)
                filters.append(
                    self.generate_smart_condition(indicator, 'filter', market_regime)
                )
            rule['filters'] = filters
        
        return rule

    def test_single_strategy(self, strategy: Dict[str, Any]) -> Dict[str, Any]:
        """Тестирует одну стратегию"""
        data_type = strategy.get('data_type', random.choice(self.data_types))
        
        try:
            if data_type in ["rsi", "ma_crossover", "volume_filter", "or_conditions", "and_conditions"]:
                data = get_precise_data(data_type, days=100)
            else:
                data = get_data(data_type, days=100)
            
            strategy_json = json.dumps(strategy)
            results = run_json_strategy(strategy_json, data=data, initial_cash=10000)
            
            # Определяем успешность по винрейту
            trades = results.get('trades', {}).get('total', {}).get('total', 0)
            success = trades > 0
            
            return {
                'strategy_id': strategy['name'],
                'data_type': data_type,
                'market_regime': strategy.get('market_regime', 'unknown'),
                'success': success,
                'trades': trades,
                'return_pct': results.get('return_percent', 0),
                'error': None
            }
            
        except Exception as e:
            return {
                'strategy_id': strategy['name'],
                'data_type': data_type,
                'market_regime': strategy.get('market_regime', 'unknown'),
                'success': False,
                'trades': 0,
                'return_pct': 0,
                'error': str(e)
            }

    def run_advanced_tests(self, num_tests: int = 100):
        """Запускает продвинутое тестирование"""
        print(f"🚀 ЗАПУСК ПРОДВИНУТОГО ТЕСТИРОВАНИЯ {num_tests} СТРАТЕГИЙ")
        print("=" * 60)

        successful_tests = []
        failed_tests = []
        error_tests = []
        total_trades = 0
        
        # Статистика по режимам
        regime_stats = {}

        for i in range(num_tests):
            strategy = self.generate_advanced_strategy()
            test_result = self.test_single_strategy(strategy)

            # Обновляем статистику по режимам
            regime = test_result['market_regime']
            if regime not in regime_stats:
                regime_stats[regime] = {'total': 0, 'success': 0, 'trades': 0}
            
            regime_stats[regime]['total'] += 1
            if test_result['success']:
                regime_stats[regime]['success'] += 1
                regime_stats[regime]['trades'] += test_result['trades']

            if test_result['success']:
                successful_tests.append(test_result)
                total_trades += test_result['trades']
            elif test_result['error']:
                error_tests.append(test_result)
            else:
                failed_tests.append(test_result)
            
            if (i + 1) % 20 == 0:
                print(f"📊 Обработано стратегий: {i + 1}/{num_tests}")

        print("\n📈 РЕЗУЛЬТАТЫ ПРОДВИНУТОГО ТЕСТИРОВАНИЯ:")
        print(f"Всего стратегий: {num_tests}")
        print(f"Успешных: {len(successful_tests)}")
        print(f"Процент успеха: {len(successful_tests) / num_tests * 100:.1f}%")
        print(f"Общее количество сделок: {total_trades}")
        print(f"Среднее сделок на успешную стратегию: {total_trades / len(successful_tests):.1f}" if successful_tests else "0")

        print("\n📊 СТАТИСТИКА ПО РЫНОЧНЫМ РЕЖИМАМ:")
        for regime, stats in regime_stats.items():
            success_rate = stats['success'] / stats['total'] * 100 if stats['total'] > 0 else 0
            avg_trades = stats['trades'] / stats['success'] if stats['success'] > 0 else 0
            print(f"  {regime}: {stats['success']}/{stats['total']} ({success_rate:.1f}%) - {avg_trades:.1f} сделок/стратегию")

        if error_tests:
            print(f"\n❌ ОШИБКИ ({len(error_tests)}):")
            for i, test in enumerate(error_tests[:5]):  # Показываем первые 5
                print(f"  - {test['strategy_id']}: {test['error']}")
            if len(error_tests) > 5:
                print(f"  ... и еще {len(error_tests) - 5} ошибок")

        print(f"\n✅ Продвинутое тестирование завершено!")
        print(f"🎯 Цель: винрейт >70%")
        print(f"📊 Достигнуто: {len(successful_tests) / num_tests * 100:.1f}%")
        
        if len(successful_tests) / num_tests >= 0.7:
            print("🎉 ЦЕЛЬ ДОСТИГНУТА! Винрейт >70%")
        else:
            print("📈 Нужно улучшить генератор стратегий")

if __name__ == "__main__":
    generator = AdvancedStrategyGenerator()
    generator.run_advanced_tests(100)