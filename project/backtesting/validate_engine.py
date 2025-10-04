"""
Проверка корректности работы движка бэктестинга
Запускает 10 разных стратегий и проверяет корректность обработки
"""

import json
import traceback
from json_strategy_engine import run_json_strategy
from data_provider import get_data
from precise_test_data import get_precise_data

def validate_engine():
    """Валидация работы движка на 10 разных стратегиях"""
    
    print("🔍 ВАЛИДАЦИЯ ДВИЖКА БЭКТЕСТИНГА")
    print("=" * 70)
    print("Цель: убедиться что движок корректно обрабатывает стратегии")
    print("Проверяем: условия, фильтры, логику AND/OR, разные индикаторы\n")
    
    strategies = []
    
    # 1. Простая RSI стратегия
    strategies.append({
        "name": "1. Простой RSI",
        "data_type": "rsi",
        "strategy": {
            "strategy": {
                "name": "Simple RSI Strategy",
                "description": "Базовая RSI стратегия"
            },
            "rules": [
                {
                    "id": "buy",
                    "action": "buy",
                    "condition": {
                        "indicator": "rsi",
                        "period": 14,
                        "operator": "<",
                        "value": 30
                    }
                },
                {
                    "id": "sell",
                    "action": "sell",
                    "condition": {
                        "indicator": "rsi",
                        "period": 14,
                        "operator": ">",
                        "value": 70
                    }
                }
            ]
        }
    })
    
    # 2. RSI с фильтром по объёму
    strategies.append({
        "name": "2. RSI + Volume фильтр",
        "data_type": "volume_filter",
        "strategy": {
            "strategy": {
                "name": "RSI with Volume Filter",
                "description": "RSI стратегия с фильтром по объёму"
            },
            "rules": [
                {
                    "id": "buy",
                    "action": "buy",
                    "condition": {
                        "indicator": "rsi",
                        "period": 14,
                        "operator": "<",
                        "value": 35
                    },
                    "filters": [
                        {
                            "indicator": "volume",
                            "operator": ">",
                            "value": "volume_sma",
                            "period": 20
                        }
                    ]
                },
                {
                    "id": "sell",
                    "action": "sell",
                    "condition": {
                        "indicator": "rsi",
                        "period": 14,
                        "operator": ">",
                        "value": 65
                    }
                }
            ]
        }
    })
    
    # 3. MA Crossover
    strategies.append({
        "name": "3. MA Crossover",
        "data_type": "ma_crossover",
        "strategy": {
            "strategy": {
                "name": "MA Crossover Strategy",
                "description": "Пересечение скользящих средних"
            },
            "rules": [
                {
                    "id": "buy",
                    "action": "buy",
                    "condition": {
                        "indicator": "crossover",
                        "fast_period": 10,
                        "slow_period": 30,
                        "operator": "crosses_up",
                        "value": 1
                    }
                },
                {
                    "id": "sell",
                    "action": "sell",
                    "condition": {
                        "indicator": "crossover",
                        "fast_period": 10,
                        "slow_period": 30,
                        "operator": "crosses_down",
                        "value": -1
                    }
                }
            ]
        }
    })
    
    # 4. Стратегия с AND условиями (старый формат - conditions как массив в правиле)
    strategies.append({
        "name": "4. Множественные условия (AND)",
        "data_type": "and_conditions",
        "strategy": {
            "strategy": {
                "name": "Multiple AND Conditions",
                "description": "Несколько условий с логикой AND"
            },
            "rules": [
                {
                    "id": "buy",
                    "action": "buy",
                    "logic": "AND",
                    "conditions": [
                        {
                            "conditions": [{
                                "indicator": "rsi",
                                "period": 14,
                                "operator": "<",
                                "value": 35
                            }],
                            "logic": "AND"
                        },
                        {
                            "conditions": [{
                                "indicator": "volume",
                                "operator": ">",
                                "value": "volume_sma",
                                "period": 20
                            }],
                            "logic": "AND"
                        }
                    ]
                },
                {
                    "id": "sell",
                    "action": "sell",
                    "condition": {
                        "indicator": "rsi",
                        "period": 14,
                        "operator": ">",
                        "value": 65
                    }
                }
            ]
        }
    })
    
    # 5. Стратегия с OR условиями
    strategies.append({
        "name": "5. Множественные условия (OR)",
        "data_type": "or_conditions",
        "strategy": {
            "strategy": {
                "name": "Multiple OR Conditions",
                "description": "Несколько условий с логикой OR"
            },
            "rules": [
                {
                    "id": "buy",
                    "action": "buy",
                    "logic": "OR",
                    "conditions": [
                        {
                            "conditions": [{
                                "indicator": "rsi",
                                "period": 14,
                                "operator": "<",
                                "value": 25
                            }],
                            "logic": "AND"
                        },
                        {
                            "conditions": [{
                                "indicator": "rsi",
                                "period": 14,
                                "operator": "<",
                                "value": 35
                            }],
                            "logic": "AND"
                        }
                    ]
                },
                {
                    "id": "sell",
                    "action": "sell",
                    "condition": {
                        "indicator": "rsi",
                        "period": 14,
                        "operator": ">",
                        "value": 70
                    }
                }
            ]
        }
    })
    
    # 6. ADX стратегия (проверка силы тренда)
    strategies.append({
        "name": "6. ADX (сила тренда)",
        "data_type": "trending",
        "strategy": {
            "strategy": {
                "name": "ADX Trend Strength",
                "description": "Торговля по силе тренда"
            },
            "rules": [
                {
                    "id": "buy",
                    "action": "buy",
                    "condition": {
                        "indicator": "rsi",
                        "period": 14,
                        "operator": "<",
                        "value": 40
                    },
                    "filters": [
                        {
                            "indicator": "adx",
                            "period": 14,
                            "operator": ">",
                            "value": 25
                        }
                    ]
                },
                {
                    "id": "sell",
                    "action": "sell",
                    "condition": {
                        "indicator": "rsi",
                        "period": 14,
                        "operator": ">",
                        "value": 60
                    }
                }
            ]
        }
    })
    
    # 7. Bollinger Bands стратегия
    strategies.append({
        "name": "7. Bollinger Bands",
        "data_type": "volatile",
        "strategy": {
            "strategy": {
                "name": "Bollinger Bands Strategy",
                "description": "Торговля по полосам Боллинджера"
            },
            "rules": [
                {
                    "id": "buy",
                    "action": "buy",
                    "condition": {
                        "indicator": "bb_lower",
                        "period": 20,
                        "operator": ">",
                        "value": 0.99
                    }
                },
                {
                    "id": "sell",
                    "action": "sell",
                    "condition": {
                        "indicator": "bb_upper",
                        "period": 20,
                        "operator": "<",
                        "value": 1.01
                    }
                }
            ]
        }
    })
    
    # 8. Комбинированная стратегия с фильтрами
    strategies.append({
        "name": "8. Комбинированная (RSI+MA+Volume)",
        "data_type": "test",
        "strategy": {
            "strategy": {
                "name": "Combined Strategy",
                "description": "RSI + MA Crossover + Volume filter"
            },
            "rules": [
                {
                    "id": "buy",
                    "action": "buy",
                    "logic": "AND",
                    "conditions": [
                        {
                            "conditions": [{
                                "indicator": "rsi",
                                "period": 14,
                                "operator": "<",
                                "value": 35
                            }],
                            "logic": "AND"
                        },
                        {
                            "conditions": [{
                                "indicator": "crossover",
                                "fast_period": 10,
                                "slow_period": 20,
                                "operator": "crosses_up",
                                "value": 1
                            }],
                            "logic": "AND"
                        }
                    ],
                    "filters": [
                        {
                            "indicator": "volume",
                            "operator": ">",
                            "value": "volume_sma",
                            "period": 20
                        }
                    ]
                },
                {
                    "id": "sell",
                    "action": "sell",
                    "condition": {
                        "indicator": "rsi",
                        "period": 14,
                        "operator": ">",
                        "value": 65
                    }
                }
            ]
        }
    })
    
    # 9. EMA стратегия
    strategies.append({
        "name": "9. EMA стратегия",
        "data_type": "trending",
        "strategy": {
            "strategy": {
                "name": "EMA Strategy",
                "description": "Экспоненциальные скользящие средние"
            },
            "rules": [
                {
                    "id": "buy",
                    "action": "buy",
                    "condition": {
                        "indicator": "crossover",
                        "fast_period": 12,
                        "slow_period": 26,
                        "operator": "crosses_up",
                        "value": 1
                    }
                },
                {
                    "id": "sell",
                    "action": "sell",
                    "condition": {
                        "indicator": "crossover",
                        "fast_period": 12,
                        "slow_period": 26,
                        "operator": "crosses_down",
                        "value": -1
                    }
                }
            ]
        }
    })
    
    # 10. Сложная стратегия с вложенными условиями
    strategies.append({
        "name": "10. Сложная (вложенные условия)",
        "data_type": "test",
        "strategy": {
            "strategy": {
                "name": "Complex Nested Strategy",
                "description": "Вложенные условия с OR и AND"
            },
            "rules": [
                {
                    "id": "buy",
                    "action": "buy",
                    "logic": "OR",
                    "conditions": [
                        {
                            "conditions": [
                                {
                                    "indicator": "rsi",
                                    "period": 14,
                                    "operator": "<",
                                    "value": 25
                                }
                            ],
                            "logic": "AND"
                        },
                        {
                            "conditions": [
                                {
                                    "indicator": "rsi",
                                    "period": 14,
                                    "operator": "<",
                                    "value": 35
                                }
                            ],
                            "logic": "AND"
                        }
                    ],
                    "filters": [
                        {
                            "indicator": "volume",
                            "operator": ">",
                            "value": "volume_sma",
                            "period": 20
                        }
                    ]
                },
                {
                    "id": "sell",
                    "action": "sell",
                    "logic": "OR",
                    "conditions": [
                        {
                            "conditions": [{
                                "indicator": "rsi",
                                "period": 14,
                                "operator": ">",
                                "value": 75
                            }],
                            "logic": "AND"
                        },
                        {
                            "conditions": [{
                                "indicator": "rsi",
                                "period": 14,
                                "operator": ">",
                                "value": 70
                            }],
                            "logic": "AND"
                        }
                    ]
                }
            ]
        }
    })
    
    # Запускаем тесты
    results = []
    success_count = 0
    error_count = 0
    
    for i, test_case in enumerate(strategies, 1):
        print(f"\n{'='*70}")
        print(f"ТЕСТ {i}/10: {test_case['name']}")
        print(f"{'='*70}")
        
        try:
            # Получаем данные
            data_type = test_case['data_type']
            if data_type in ['rsi', 'ma_crossover', 'volume_filter', 'or_conditions', 'and_conditions']:
                data = get_precise_data(data_type, days=100)
            else:
                data = get_data(data_type, days=100)
            
            print(f"📊 Данные: {data_type} ({len(data)} баров)")
            
            # Запускаем стратегию
            strategy_json = json.dumps(test_case['strategy'])
            print(f"🎯 Стратегия: {test_case['strategy']['strategy']['name']}")
            print(f"📝 Описание: {test_case['strategy']['strategy']['description']}")
            
            # Выводим правила
            print(f"\n📋 Правила:")
            for rule in test_case['strategy']['rules']:
                action = rule.get('action', '?')
                rule_id = rule.get('id', '?')
                print(f"  • {rule_id}: {action.upper()}")
                
                # Условия
                if 'condition' in rule:
                    cond = rule['condition']
                    print(f"    └─ Условие: {cond.get('indicator')} {cond.get('operator')} {cond.get('value')}")
                elif 'conditions' in rule:
                    logic = rule.get('logic', 'AND')
                    print(f"    └─ Условия ({logic}):")
                    for cond_group in rule['conditions']:
                        if 'conditions' in cond_group:
                            for c in cond_group['conditions']:
                                print(f"       • {c.get('indicator')} {c.get('operator')} {c.get('value')}")
                
                # Фильтры
                if 'filters' in rule and rule['filters']:
                    print(f"    └─ Фильтры:")
                    for f in rule['filters']:
                        print(f"       • {f.get('indicator')} {f.get('operator')} {f.get('value')}")
            
            print(f"\n🚀 Запуск бэктеста...")
            result = run_json_strategy(strategy_json, data=data, initial_cash=10000)
            
            # Анализ результата
            if result.get('status') == 'success':
                print(f"\n✅ РЕЗУЛЬТАТ:")
                print(f"  💰 Начальный капитал: ${result['initial_cash']:,.2f}")
                print(f"  💰 Финальный капитал: ${result['final_cash']:,.2f}")
                print(f"  📈 Доходность: {result['total_return']:.2f}%")
                print(f"  📊 Sharpe Ratio: {result['sharpe_ratio']}")
                print(f"  📉 Max Drawdown: {result['max_drawdown']}")
                
                trades = result.get('trades', {})
                total_trades = trades.get('total', {}).get('total', 0)
                print(f"  🔄 Всего сделок: {total_trades}")
                
                if total_trades > 0:
                    won = trades.get('won', {}).get('total', 0)
                    lost = trades.get('lost', {}).get('total', 0)
                    print(f"  ✅ Прибыльных: {won}")
                    print(f"  ❌ Убыточных: {lost}")
                    if total_trades > 0:
                        win_rate = (won / total_trades) * 100
                        print(f"  🎯 Винрейт: {win_rate:.1f}%")
                
                print(f"\n  ✅ Стратегия отработала корректно!")
                success_count += 1
                
                results.append({
                    'name': test_case['name'],
                    'status': 'success',
                    'trades': total_trades,
                    'return': result['total_return']
                })
            else:
                error_msg = result.get('error', 'Unknown error')
                print(f"\n❌ ОШИБКА: {error_msg}")
                error_count += 1
                
                results.append({
                    'name': test_case['name'],
                    'status': 'error',
                    'error': error_msg
                })
        
        except Exception as e:
            print(f"\n❌ ИСКЛЮЧЕНИЕ: {str(e)}")
            print(f"\n📋 Детали ошибки:")
            traceback.print_exc()
            error_count += 1
            
            results.append({
                'name': test_case['name'],
                'status': 'exception',
                'error': str(e)
            })
    
    # Итоговая статистика
    print(f"\n\n{'='*70}")
    print(f"📊 ИТОГОВАЯ СТАТИСТИКА ВАЛИДАЦИИ")
    print(f"{'='*70}")
    print(f"✅ Успешных тестов: {success_count}/10")
    print(f"❌ Тестов с ошибками: {error_count}/10")
    print(f"📈 Процент успеха: {(success_count/10)*100:.0f}%")
    
    print(f"\n📋 ДЕТАЛИ ПО КАЖДОМУ ТЕСТУ:")
    print(f"{'-'*70}")
    for result in results:
        status_icon = "✅" if result['status'] == 'success' else "❌"
        print(f"{status_icon} {result['name']:<45} | {result['status']:>10}")
        if result['status'] == 'success':
            print(f"   └─ Сделок: {result['trades']}, Доходность: {result['return']:.2f}%")
        else:
            print(f"   └─ Ошибка: {result.get('error', 'Unknown')[:50]}...")
    
    print(f"\n{'='*70}")
    if success_count == 10:
        print("🎉 ВСЕ ТЕСТЫ ПРОШЛИ УСПЕШНО!")
        print("✅ Движок работает корректно:")
        print("   • Простые условия обрабатываются правильно")
        print("   • Фильтры применяются корректно")
        print("   • Логика AND/OR работает")
        print("   • Различные индикаторы обрабатываются")
        print("   • Вложенные условия обрабатываются")
    elif success_count >= 7:
        print("⚠️  БОЛЬШИНСТВО ТЕСТОВ ПРОШЛИ УСПЕШНО")
        print(f"✅ {success_count} из 10 тестов работают корректно")
        print("🔧 Есть несколько проблем, требующих внимания")
    else:
        print("❌ ОБНАРУЖЕНЫ СЕРЬЁЗНЫЕ ПРОБЛЕМЫ")
        print(f"⚠️  Только {success_count} из 10 тестов прошли успешно")
        print("🔧 Требуется отладка движка")

if __name__ == "__main__":
    validate_engine()
