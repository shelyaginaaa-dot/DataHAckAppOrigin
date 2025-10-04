#!/usr/bin/env python3
"""
Конвертер текстового описания стратегии в JSON
Использует LLM для преобразования естественного языка в структурированный JSON
"""

import os
import sys
import json
from pathlib import Path
from typing import Dict, Any, Optional

# Для использования OpenRouter API (как в проекте AI Hack)
try:
    import requests
except ImportError:
    print("❌ Требуется библиотека requests. Установите: pip install requests")
    sys.exit(1)


def load_conversion_prompt() -> str:
    """Загружает промпт для конвертации стратегий"""
    prompt_file = Path(__file__).parent / "STRATEGY_CONVERSION_PROMPT.txt"
    
    if not prompt_file.exists():
        raise FileNotFoundError(f"Файл промпта не найден: {prompt_file}")
    
    with open(prompt_file, 'r', encoding='utf-8') as f:
        return f.read()


def call_llm(
    messages: list[dict[str, str]], 
    api_key: Optional[str] = None,
    model: str = "anthropic/claude-3.5-sonnet",
    temperature: float = 0.0,
    max_tokens: int = 2000
) -> dict[str, Any]:
    """
    Вызывает LLM через OpenRouter API
    
    Args:
        messages: Список сообщений [{"role": "system/user", "content": "..."}]
        api_key: API ключ OpenRouter (если None, берётся из переменной окружения)
        model: Модель для использования
        temperature: Температура генерации (0.0 = детерминированный)
        max_tokens: Максимальное количество токенов в ответе
    
    Returns:
        Словарь с ответом LLM
    """
    # Используем захардкоженный API ключ если не передан
    if api_key is None:
        api_key = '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'
    
    url = "https://openrouter.ai/api/v1/chat/completions"
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://localhost",      # требуется OpenRouter
        "X-Title": "Finam Strategy Converter",    # имя приложения
        "User-Agent": "FinamStrategyConverter/1.0"  # полезно для стабильности
    }
    
    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens
    }
    
    response = requests.post(url, headers=headers, json=payload, timeout=60)
    response.raise_for_status()
    
    return response.json()


def text_to_strategy_json(
    description: str,
    api_key: Optional[str] = None,
    model: str = "anthropic/claude-3.5-sonnet",
    verbose: bool = False
) -> Dict[str, Any]:
    """
    Преобразует текстовое описание стратегии в JSON
    
    Args:
        description: Текстовое описание стратегии
        api_key: API ключ OpenRouter
        model: Модель LLM для использования
        verbose: Выводить ли детальную информацию
    
    Returns:
        Словарь с JSON-стратегией
    """
    if verbose:
        print("📖 Загрузка промпта для конвертации...")
    
    # Загружаем системный промпт
    system_prompt = load_conversion_prompt()
    
    if verbose:
        print(f"✅ Промпт загружен ({len(system_prompt)} символов)")
        print(f"\n📝 Описание стратегии:")
        print(f"   {description}")
        print(f"\n🤖 Отправка запроса к LLM ({model})...")
    
    # Формируем сообщения
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"Преобразуй следующее описание стратегии в JSON:\n\n{description}"}
    ]
    
    # Вызываем LLM
    try:
        response = call_llm(
            messages=messages,
            api_key=api_key,
            model=model,
            temperature=0.0,  # Детерминированный вывод
            max_tokens=2000
        )
        
        # Извлекаем ответ
        llm_response = response['choices'][0]['message']['content'].strip()
        
        if verbose:
            print(f"✅ Получен ответ от LLM ({len(llm_response)} символов)")
            print(f"\n📄 Ответ LLM:")
            print("=" * 70)
            print(llm_response)
            print("=" * 70)
        
        # Парсим JSON
        # Убираем markdown форматирование если есть
        if llm_response.startswith("```json"):
            llm_response = llm_response[7:]
        if llm_response.startswith("```"):
            llm_response = llm_response[3:]
        if llm_response.endswith("```"):
            llm_response = llm_response[:-3]
        
        llm_response = llm_response.strip()
        
        strategy_json = json.loads(llm_response)
        
        if verbose:
            print(f"\n✅ JSON успешно распарсен!")
        
        # Валидируем стратегию
        is_valid, validation_errors = validate_strategy_json(strategy_json)
        
        if not is_valid:
            error_msg = "❌ Ошибки валидации стратегии:\n" + "\n".join(f"   • {error}" for error in validation_errors)
            if verbose:
                print(error_msg)
            raise ValueError(error_msg)
        
        # Добавляем averaging по умолчанию если отсутствует
        if "averaging" not in strategy_json:
            strategy_json["averaging"] = False
        
        if verbose:
            print("✅ Стратегия успешно валидирована!")
        
        return strategy_json
        
    except requests.exceptions.RequestException as e:
        raise RuntimeError(f"Ошибка при вызове API: {e}")
    except json.JSONDecodeError as e:
        raise ValueError(f"Ошибка парсинга JSON: {e}\n\nОтвет LLM:\n{llm_response}")
    except Exception as e:
        raise RuntimeError(f"Неожиданная ошибка: {e}")


def validate_strategy_json(strategy: Dict[str, Any]) -> tuple[bool, list[str]]:
    """
    Валидирует JSON-стратегию
    
    Args:
        strategy: Словарь со стратегией
    
    Returns:
        (is_valid, errors) - флаг валидности и список ошибок
    """
    errors = []
    
    # Проверяем наличие ошибки от LLM
    if "error" in strategy:
        errors.append(strategy["error"])
        return False, errors
    
    # Проверяем обязательные поля
    required_fields = ["name", "symbol", "timeframe", "test_days", "rules"]
    for field in required_fields:
        if field not in strategy:
            errors.append(f"Отсутствует обязательное поле: {field}")
    
    if 'rules' not in strategy:
        return False, errors
    
    if not isinstance(strategy['rules'], list):
        errors.append("Поле 'rules' должно быть массивом")
        return False, errors
    
    if len(strategy['rules']) == 0:
        errors.append("Массив 'rules' пуст")
        return False, errors
    
    # КРИТИЧЕСКАЯ ПРОВЕРКА: наличие правил покупки и продажи
    buy_rules = [rule for rule in strategy["rules"] if rule.get("action") == "buy"]
    sell_rules = [rule for rule in strategy["rules"] if rule.get("action") == "sell"]
    
    if not buy_rules:
        errors.append("ОШИБКА: Стратегия должна содержать минимум одно правило покупки (buy)")
    
    if not sell_rules:
        errors.append("ОШИБКА: Стратегия должна содержать минимум одно правило продажи (sell)")
    
    # Проверка количества действий: 2 или 3 (buy+sell [+ averaging buy])
    actions_count = len(strategy["rules"])
    if actions_count < 2 or actions_count > 3:
        errors.append("ОШИБКА: Количество действий должно быть 2 или 3 (buy+sell [+ averaging])")
    
    # Проверка индикаторов: только разрешённые
    allowed_indicators = {
        'rsi', 'ma', 'ema', 'crossover', 'volume', 'volume_sma', 'atr', 'bb', 'bb_upper', 'bb_lower', 'macd', 'adx'
    }
    for rule in strategy["rules"]:
        # поддержка форматов condition/conditions
        conds = []
        if 'conditions' in rule and isinstance(rule['conditions'], list):
            for c in rule['conditions']:
                if isinstance(c, dict) and 'indicator' in c:
                    conds.append(c)
        elif 'condition' in rule and isinstance(rule['condition'], dict):
            conds.append(rule['condition'])
        
        for c in conds:
            ind = c.get('indicator')
            op = c.get('operator')
            val = c.get('value')
            if not ind or ind not in allowed_indicators:
                errors.append("ОШИБКА: Условие должно явно содержать индикатор из списка разрешённых")
            if not op:
                errors.append("ОШИБКА: Условие должно содержать оператор сравнения")
            if val is None:
                errors.append("ОШИБКА: Условие должно содержать числовой порог/значение")
    
    if errors:
        return False, errors
    
    # Валидные индикаторы
    valid_indicators = {
        'rsi', 'ma', 'ema', 'crossover', 'volume', 'volume_sma', 
        'atr', 'bb', 'bb_upper', 'bb_lower', 'macd', 'adx'
    }
    
    # Валидные операторы
    valid_operators = {'<', '>', '<=', '>=', '==', '!=', 'crosses_up', 'crosses_down'}
    
    # Валидные действия
    valid_actions = {'buy', 'sell'}
    
    # Проверяем каждое правило
    for i, rule in enumerate(strategy['rules']):
        rule_prefix = f"Правило #{i+1}"
        
        # Проверяем action
        if 'action' not in rule:
            errors.append(f"{rule_prefix}: отсутствует 'action'")
        elif rule['action'] not in valid_actions:
            errors.append(f"{rule_prefix}: некорректное значение 'action' (должно быть 'buy' или 'sell')")
        
        # Проверяем conditions
        if 'conditions' in rule:
            if not isinstance(rule['conditions'], list):
                errors.append(f"{rule_prefix}: 'conditions' должно быть массивом")
            else:
                for j, condition in enumerate(rule['conditions']):
                    if 'indicator' in condition:
                        # Простое условие
                        if condition['indicator'] not in valid_indicators:
                            errors.append(f"{rule_prefix}, условие #{j+1}: неизвестный индикатор '{condition['indicator']}'")
                        
                        if 'operator' in condition and condition['operator'] not in valid_operators:
                            errors.append(f"{rule_prefix}, условие #{j+1}: неизвестный оператор '{condition['operator']}'")
        
        # Проверяем filters
        if 'filters' in rule:
            if not isinstance(rule['filters'], list):
                errors.append(f"{rule_prefix}: 'filters' должно быть массивом")
            else:
                for j, filt in enumerate(rule['filters']):
                    if 'indicator' not in filt:
                        errors.append(f"{rule_prefix}, фильтр #{j+1}: отсутствует 'indicator'")
                    elif filt['indicator'] not in valid_indicators:
                        errors.append(f"{rule_prefix}, фильтр #{j+1}: неизвестный индикатор '{filt['indicator']}'")
    
    return len(errors) == 0, errors


def save_strategy(strategy: Dict[str, Any], output_file: str):
    """Сохраняет стратегию в JSON файл"""
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(strategy, f, ensure_ascii=False, indent=2)
    print(f"💾 Стратегия сохранена в: {output_file}")


def main():
    """Основная функция для тестирования"""
    
    print("=" * 70)
    print("🚀 TEXT-TO-STRATEGY CONVERTER")
    print("=" * 70)
    
    # Используем захардкоженный API ключ
    api_key = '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'
    print(f"\n✅ API ключ установлен")
    
    # Тестовые примеры
    test_cases = [
        "Покупай когда RSI меньше 30, продавай когда больше 50",
        "Купить при пересечении EMA(10) выше EMA(20) с подтверждением объёма",
        "Золотой крест с ADX больше 25",
    ]
    
    # Если есть аргумент командной строки, используем его
    if len(sys.argv) > 1:
        description = " ".join(sys.argv[1:])
        test_cases = [description]
    
    for i, description in enumerate(test_cases, 1):
        print(f"\n{'=' * 70}")
        print(f"ПРИМЕР #{i}")
        print(f"{'=' * 70}")
        
        try:
            # Конвертируем текст в JSON
            strategy = text_to_strategy_json(
                description=description,
                api_key=api_key,
                verbose=True
            )
            
            # Валидируем
            print(f"\n🔍 Валидация стратегии...")
            is_valid, errors = validate_strategy_json(strategy)
            
            if is_valid:
                print(f"✅ Стратегия валидна!")
                
                # Сохраняем
                output_file = f"strategy_example_{i}.json"
                save_strategy(strategy, output_file)
                
                # Красиво выводим
                print(f"\n📊 Финальный JSON:")
                print("=" * 70)
                print(json.dumps(strategy, ensure_ascii=False, indent=2))
                print("=" * 70)
            else:
                print(f"❌ Стратегия невалидна!")
                print(f"\n🔴 Ошибки:")
                for error in errors:
                    print(f"   - {error}")
        
        except Exception as e:
            print(f"\n❌ ОШИБКА: {e}")
            import traceback
            traceback.print_exc()
        
        if i < len(test_cases):
            print(f"\n{'=' * 70}")
            input("Нажмите Enter для следующего примера...")


if __name__ == '__main__':
    main()
