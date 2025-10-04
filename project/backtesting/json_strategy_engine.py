"""
Движок для выполнения JSON-стратегий
Принимает JSON-инструкции и выполняет бэктест через Backtrader
"""

import backtrader as bt
import pandas as pd
import numpy as np
import json
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional

def validate_strategy_config(strategy_config: Dict[str, Any]) -> List[str]:
    """
    Валидирует конфигурацию стратегии
    
    Returns:
        Список ошибок валидации (пустой если ошибок нет)
    """
    errors = []
    
    # Проверяем обязательные поля
    if 'rules' not in strategy_config:
        errors.append("Отсутствует поле 'rules'")
        return errors
    
    rules = strategy_config['rules']
    if not isinstance(rules, list) or len(rules) == 0:
        errors.append("Поле 'rules' должно быть непустым списком")
        return errors
    
    # Проверяем каждое правило
    for i, rule in enumerate(rules):
        if not isinstance(rule, dict):
            errors.append(f"Правило {i+1} должно быть объектом")
            continue
        
        # Проверяем action
        if 'action' not in rule:
            errors.append(f"Правило {i+1}: отсутствует поле 'action'")
        elif rule['action'] not in ['buy', 'sell']:
            errors.append(f"Правило {i+1}: action должно быть 'buy' или 'sell'")
        
        # Проверяем условия
        has_conditions = 'conditions' in rule or 'condition' in rule
        if not has_conditions:
            errors.append(f"Правило {i+1}: отсутствуют условия ('conditions' или 'condition')")
        
        # Проверяем структуру условий
        if 'conditions' in rule:
            conditions = rule['conditions']
            if not isinstance(conditions, list):
                errors.append(f"Правило {i+1}: 'conditions' должно быть списком")
            else:
                for j, condition in enumerate(conditions):
                    condition_errors = validate_condition(condition, f"Правило {i+1}, условие {j+1}")
                    errors.extend(condition_errors)
        
        if 'condition' in rule:
            condition_errors = validate_condition(rule['condition'], f"Правило {i+1}")
            errors.extend(condition_errors)
    
    return errors

def validate_condition(condition: Dict[str, Any], context: str) -> List[str]:
    """Валидирует отдельное условие"""
    errors = []
    
    if not isinstance(condition, dict):
        errors.append(f"{context}: условие должно быть объектом")
        return errors
    
    # Если это группа условий
    if 'conditions' in condition:
        if 'logic' in condition and condition['logic'] not in ['AND', 'OR']:
            errors.append(f"{context}: logic должно быть 'AND' или 'OR'")
        return errors
    
    # Проверяем обязательные поля для индикатора
    required_fields = ['indicator', 'operator']
    for field in required_fields:
        if field not in condition:
            errors.append(f"{context}: отсутствует поле '{field}'")
    
    # Проверяем индикатор
    if 'indicator' in condition:
        valid_indicators = ['rsi', 'ma', 'ema', 'volume', 'volume_sma', 'atr', 'bb_upper', 'bb_lower', 'macd', 'crossover', 'adx']
        if condition['indicator'] not in valid_indicators:
            errors.append(f"{context}: неизвестный индикатор '{condition['indicator']}'")
    
    # Проверяем оператор
    if 'operator' in condition:
        valid_operators = ['<', '>', '<=', '>=', '==', '!=', 'crosses_up', 'crosses_down']
        if condition['operator'] not in valid_operators:
            errors.append(f"{context}: неизвестный оператор '{condition['operator']}'")
    
    return errors

class JSONStrategyEngine:
    """Движок для выполнения JSON-стратегий"""
    
    def __init__(self):
        self.indicators_config = {
            'rsi': {'class': 'RSI', 'range': (0, 100), 'levels': [30, 70]},
            'ma': {'class': 'SimpleMovingAverage', 'range': 'price', 'levels': []},
            'ema': {'class': 'ExponentialMovingAverage', 'range': 'price', 'levels': []},
            'volume': {'class': 'Volume', 'range': 'absolute', 'levels': []},
            'atr': {'class': 'AverageTrueRange', 'range': 'absolute', 'levels': []},
            'bb': {'class': 'BollingerBands', 'range': 'price', 'levels': ['upper', 'lower']},
            'macd': {'class': 'MACD', 'range': 'oscillator', 'levels': [0]},
            'crossover': {'class': 'CrossOver', 'range': 'signal', 'levels': [-1, 0, 1]},
            'adx': {'class': 'ADX', 'range': (0, 100), 'levels': [25]},
            'volume_sma': {'class': 'VolumeSMA', 'range': 'absolute', 'levels': []}
        }
        
    def get_finam_data(self, symbol: str, days: int = 30, timeframe: str = "H1") -> pd.DataFrame:
        """
        Получает реальные данные через Finam API
        
        Args:
            symbol: Тикер инструмента (например, SBER@MISX)
            days: Количество дней для получения данных
            timeframe: Таймфрейм (H1, D, etc.)
        
        Returns:
            DataFrame с OHLCV данными
        """
        import sys
        import os
        sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        from finam_api_integration import create_integration_from_config
        
        # Создаем клиент Finam API
        finam = create_integration_from_config()
        if finam is None:
            raise ValueError("Не удалось создать клиент Finam API. Проверьте jwt_token.txt")
        
        # Конвертируем таймфрейм в формат Finam
        timeframe_map = {
            "M1": "TIME_FRAME_M1",
            "M5": "TIME_FRAME_M5", 
            "M15": "TIME_FRAME_M15",
            "M30": "TIME_FRAME_M30",
            "H1": "TIME_FRAME_H1",
            "H4": "TIME_FRAME_H4",
            "D": "TIME_FRAME_D",
            "W": "TIME_FRAME_W"
        }
        
        finam_timeframe = timeframe_map.get(timeframe, "TIME_FRAME_H1")
        
        # Получаем данные
        result = finam.get_bars(symbol, finam_timeframe, days)
        
        if not result.get("success"):
            raise ValueError(f"Ошибка получения данных: {result.get('message', 'Неизвестная ошибка')}")
        
        bars = result.get("bars", [])
        if not bars:
            raise ValueError(f"Нет данных для {symbol}")
        
        # Конвертируем в pandas DataFrame
        data_rows = []
        for bar in bars:
            try:
                row = {
                    'Open': float(bar['open']['value']),
                    'High': float(bar['high']['value']),
                    'Low': float(bar['low']['value']),
                    'Close': float(bar['close']['value']),
                    'Volume': int(float(bar.get('volume', {}).get('value', 0)))  # Сначала float, потом int
                }
                
                # Парсим timestamp
                timestamp_str = bar.get('timestamp', '')
                if timestamp_str:
                    timestamp = pd.to_datetime(timestamp_str)
                    data_rows.append((timestamp, row))
            except (KeyError, ValueError, TypeError) as e:
                print(f"⚠️ Пропускаем некорректный бар: {e}")
                continue
        
        if not data_rows:
            raise ValueError(f"Не удалось обработать данные для {symbol}")
        
        # Создаем DataFrame
        timestamps, rows = zip(*data_rows)
        df = pd.DataFrame(rows, index=timestamps)
        df.sort_index(inplace=True)
        
        return df

class JSONStrategy(bt.Strategy):
    """Стратегия, созданная из JSON-инструкций"""
    
    def __init__(self, strategy_config: Dict[str, Any], progress_callback=None):
        self.config = strategy_config
        self.rules = strategy_config.get('rules', [])
        self.progress_callback = progress_callback
        self.bar_count = 0
        self.last_progress_bar = 0
        
        # Инициализируем индикаторы
        self.indicators = {}
        self._init_indicators()
        
        # Вычисляем минимальное количество баров для разогрева
        self.min_bars_required = self._calculate_min_bars()
        
        # Состояние стратегии
        self.initial_buy_done = False
        self.averaging_enabled = strategy_config.get('averaging', False)  # Из конфига
        self.averaging_count = 0
        self.max_averaging = 2 if self.averaging_enabled else 0  # Если усреднение отключено, то 0
        
        # Для отслеживания сделок
        self.trade_count = 0
        self.bar_count = 0  # Счётчик баров
        self.warmup_complete = False
        
        # Логи для графика
        self.trades_log = []
        self.equity_log = []
        
    def _init_indicators(self):
        """Инициализируем все необходимые индикаторы"""
        indicators_needed = set()
        for rule in self.rules:
            # Поддерживаем как старый формат (condition), так и новый (conditions)
            if 'conditions' in rule:
                for cond_group in rule.get('conditions', []):
                    if 'conditions' in cond_group: # Nested conditions
                        for condition in cond_group['conditions']:
                            if 'indicator' in condition:
                                indicators_needed.add(condition['indicator'])
                    else: # Single condition in a group
                        if 'indicator' in cond_group:
                            indicators_needed.add(cond_group['indicator'])
            else:
                condition = rule.get('condition', {})
                if 'indicator' in condition:
                    indicators_needed.add(condition['indicator'])
            
            # Проверяем фильтры
            filters = rule.get('filters', [])
            for filt in filters:
                if 'indicator' in filt:
                    indicators_needed.add(filt['indicator'])
        
        # Создаем индикаторы
        for indicator_name in indicators_needed:
            if indicator_name == 'rsi':
                period = self._get_indicator_period(indicator_name)
                self.indicators['rsi'] = bt.indicators.RSI(self.data.close, period=period)
            
            elif indicator_name == 'ma':
                period = self._get_indicator_period(indicator_name)
                self.indicators['ma'] = bt.indicators.SimpleMovingAverage(self.data.close, period=period)
            
            elif indicator_name == 'ema':
                period = self._get_indicator_period(indicator_name)
                self.indicators['ema'] = bt.indicators.ExponentialMovingAverage(self.data.close, period=period)
            
            elif indicator_name == 'volume':
                self.indicators['volume'] = self.data.volume
            
            elif indicator_name == 'volume_sma':
                period = self._get_indicator_period(indicator_name)
                self.indicators['volume_sma'] = bt.indicators.SimpleMovingAverage(self.data.volume, period=period)
            
            elif indicator_name == 'atr':
                period = self._get_indicator_period(indicator_name)
                self.indicators['atr'] = bt.indicators.AverageTrueRange(self.data, period=period)
            
            elif indicator_name == 'bb':
                period = self._get_indicator_period(indicator_name)
                devfactor = 2  # По умолчанию
                self.indicators['bb'] = bt.indicators.BollingerBands(self.data.close, period=period, devfactor=devfactor)
            
            elif indicator_name == 'bb_upper':
                period = self._get_indicator_period('bb')
                devfactor = 2
                bb = bt.indicators.BollingerBands(self.data.close, period=period, devfactor=devfactor)
                self.indicators['bb_upper'] = bb.lines.top
            
            elif indicator_name == 'bb_lower':
                period = self._get_indicator_period('bb')
                devfactor = 2
                bb = bt.indicators.BollingerBands(self.data.close, period=period, devfactor=devfactor)
                self.indicators['bb_lower'] = bb.lines.bot
            
            elif indicator_name == 'macd':
                fast = 12
                slow = 26
                signal = 9
                self.indicators['macd'] = bt.indicators.MACD(self.data.close, period_me1=fast, period_me2=slow, period_signal=signal)
            
            elif indicator_name == 'crossover':
                fast_period = self._get_indicator_period(indicator_name, 'fast_period')
                slow_period = self._get_indicator_period(indicator_name, 'slow_period')
                fast_ma = bt.indicators.SimpleMovingAverage(self.data.close, period=fast_period)
                slow_ma = bt.indicators.SimpleMovingAverage(self.data.close, period=slow_period)
                self.indicators['crossover'] = bt.indicators.CrossOver(fast_ma, slow_ma)
            
            elif indicator_name == 'adx':
                period = self._get_indicator_period(indicator_name)
                self.indicators['adx'] = bt.indicators.ADX(self.data, period=period)
    
    def _get_indicator_period(self, indicator_name: str, param_name: str = 'period') -> int:
        """Получает период для индикатора из правил"""
        for rule in self.rules:
            condition = rule.get('condition', {})
            if condition.get('indicator') == indicator_name and param_name in condition:
                return condition[param_name]
            
            filters = rule.get('filters', [])
            for filt in filters:
                if filt.get('indicator') == indicator_name and param_name in filt:
                    return filt[param_name]
        
        # Возвращаем значения по умолчанию
        defaults = {
            'rsi': 14, 'ma': 20, 'ema': 20, 'volume_sma': 20, 
            'atr': 14, 'bb': 20, 'adx': 14, 'fast_period': 10, 'slow_period': 30
        }
        return defaults.get(param_name, 14)
    
    def _calculate_min_bars(self) -> int:
        """Вычисляет минимальное количество баров для разогрева всех индикаторов"""
        max_period = 0
        
        for rule in self.rules:
            # Проверяем condition (старый формат)
            if 'condition' in rule:
                condition = rule['condition']
                period = self._extract_period_from_condition(condition)
                max_period = max(max_period, period)
            
            # Проверяем conditions (новый формат)
            if 'conditions' in rule:
                for cond_group in rule['conditions']:
                    if 'conditions' in cond_group:
                        for condition in cond_group['conditions']:
                            period = self._extract_period_from_condition(condition)
                            max_period = max(max_period, period)
                    else:
                        period = self._extract_period_from_condition(cond_group)
                        max_period = max(max_period, period)
            
            # Проверяем filters
            if 'filters' in rule:
                for filt in rule['filters']:
                    period = self._extract_period_from_condition(filt)
                    max_period = max(max_period, period)
        
        # Добавляем запас в 5 баров для стабильности
        return max_period + 5 if max_period > 0 else 20
    
    def _extract_period_from_condition(self, condition: Dict[str, Any]) -> int:
        """Извлекает период из условия"""
        indicator = condition.get('indicator')
        
        # Явно указанный period
        if 'period' in condition:
            return condition['period']
        
        # Для crossover берём максимум из fast и slow
        if indicator == 'crossover':
            fast = condition.get('fast_period', 10)
            slow = condition.get('slow_period', 30)
            return max(fast, slow)
        
        # Значения по умолчанию
        defaults = {
            'rsi': 14, 'ma': 20, 'ema': 20, 'volume_sma': 20,
            'atr': 14, 'bb': 20, 'adx': 14, 'macd': 26
        }
        return defaults.get(indicator, 0)
    
    def _check_condition(self, condition: Dict[str, Any]) -> bool:
        """Проверяет условие"""
        indicator_name = condition.get('indicator')
        operator = condition.get('operator')
        value = condition.get('value')
        
        if indicator_name not in self.indicators:
            return False
        
        # Проверяем, что индикатор имеет достаточно данных
        try:
            indicator_value = self.indicators[indicator_name][0]
            # Проверяем, что значение не NaN
            if pd.isna(indicator_value):
                return False
        except (IndexError, KeyError):
            # Недостаточно данных для расчета индикатора
            return False
        
        # Обрабатываем специальные случаи значений
        if isinstance(value, str):
            if value == 'volume_sma':
                if 'volume_sma' in self.indicators:
                    value = self.indicators['volume_sma'][0]
                else:
                    return False
            else:
                return False
        
        if operator == '<':
            return indicator_value < value
        elif operator == '>':
            return indicator_value > value
        elif operator == '<=':
            return indicator_value <= value
        elif operator == '>=':
            return indicator_value >= value
        elif operator == '==':
            return indicator_value == value
        elif operator == '!=':
            return indicator_value != value
        elif operator == 'crosses_up':
            return indicator_value > 0
        elif operator == 'crosses_down':
            return indicator_value < 0
        
        return False
    
    def _check_filters(self, filters: List[Dict[str, Any]]) -> bool:
        """Проверяет фильтры"""
        for filt in filters:
            if not self._check_condition(filt):
                return False
        return True
    
    def _check_conditions_group(self, conditions: List[Dict[str, Any]], logic: str = "AND") -> bool:
        """Проверяет группу условий с логикой AND или OR"""
        if not conditions:
            return False
        
        if logic == "OR":
            # Хотя бы одно условие должно выполняться
            for condition_group in conditions:
                if 'conditions' in condition_group:
                    # Это группа условий
                    group_conditions = condition_group['conditions']
                    group_logic = condition_group.get('logic', 'AND')
                    if self._check_conditions_group(group_conditions, group_logic):
                        return True
                else:
                    # Это одиночное условие
                    if self._check_condition(condition_group):
                        return True
            return False
        else:  # AND
            # Все условия должны выполняться
            for condition_group in conditions:
                if 'conditions' in condition_group:
                    # Это группа условий
                    group_conditions = condition_group['conditions']
                    group_logic = condition_group.get('logic', 'AND')
                    if not self._check_conditions_group(group_conditions, group_logic):
                        return False
                else:
                    # Это одиночное условие
                    if not self._check_condition(condition_group):
                        return False
            return True

    def next(self):
        """Основная логика стратегии"""
        self.bar_count += 1
        current_price = self.data.close[0]
        
        # Отправляем прогресс каждые 20 баров
        if self.progress_callback and (self.bar_count - self.last_progress_bar) >= 20:
            progress_msg = f"📊 Обработано {self.bar_count} баров, цена: ${current_price:.2f}"
            if hasattr(self, 'position') and self.position.size > 0:
                progress_msg += f", позиция: {self.position.size}"
            self.progress_callback(progress_msg)
            self.last_progress_bar = self.bar_count
        
        # Пропускаем бары разогрева (warmup period)
        if self.bar_count < self.min_bars_required:
            if self.bar_count == 1:
                msg = f"⏳ Разогрев индикаторов: пропускаем первые {self.min_bars_required} баров..."
                print(msg)
                if self.progress_callback:
                    self.progress_callback(msg)
            return
        
        # Логируем завершение разогрева
        if not self.warmup_complete:
            self.warmup_complete = True
            msg = f"✅ Разогрев завершён на баре {self.bar_count}. Начинаем торговлю..."
            print(msg)
            if self.progress_callback:
                self.progress_callback(msg)
        
        # Логируем кривую капитала
        current_equity = self.broker.getvalue()
        self.equity_log.append({
            'datetime': self.data.datetime.datetime(0),
            'value': current_equity
        })
        
        # Логируем текущее состояние (только после разогрева)
        if hasattr(self, 'indicators') and 'rsi' in self.indicators:
            rsi_value = self.indicators['rsi'][0]
            print(f"Бар {self.bar_count} | Цена: {current_price:.2f}, RSI: {rsi_value:.2f}, Позиция: {self.position.size}")
        
        # Обрабатываем правила
        action_executed_this_bar = False
        for rule in self.rules:
            action = rule.get('action')
            filters = rule.get('filters', [])
            
            # Поддерживаем как старый формат (condition), так и новый (conditions)
            if 'conditions' in rule:
                # Новый формат с поддержкой ИЛИ
                conditions = rule.get('conditions', [])
                logic = rule.get('logic', 'AND')

                # Проверяем группу условий
                if not self._check_conditions_group(conditions, logic):
                    continue
            elif 'condition' in rule:
                # Старый формат (обратная совместимость)
                condition = rule.get('condition', {})
                if not self._check_condition(condition):
                    continue
            else:
                # Нет условий - пропускаем правило
                continue
            
            # Проверяем фильтры
            if filters and not self._check_filters(filters):
                continue
            
            # Выполняем действие (не более одного действия на бар)
            if action_executed_this_bar:
                continue
            if action == 'buy':
                if not self.position:
                    # Первая покупка на 25% от капитала
                    size = int(self.broker.get_cash() * 0.25 / current_price)
                    if size > 0:
                        self.buy(size=size)
                        self.initial_buy_done = True
                        self.averaging_count = 0
                        self.trade_count += 1
                        
                        # Логируем сделку
                        self.trades_log.append({
                            'datetime': self.data.datetime.datetime(0),
                            'type': 'buy',
                            'price': current_price,
                            'size': size,
                            'trade_id': self.trade_count
                        })
                        
                        msg = f"🟢 Покупка #{self.trade_count} ({size} акций)"
                        print(msg)
                        if self.progress_callback:
                            self.progress_callback(msg)
                        action_executed_this_bar = True
                elif self.averaging_enabled and self.averaging_count < self.max_averaging:
                    # Усреднение только если разрешено
                    size = int(self.broker.get_cash() * 0.1 / current_price)
                    if size > 0:
                        self.buy(size=size)
                        self.averaging_count += 1
                        
                        # Логируем усреднение
                        self.trades_log.append({
                            'datetime': self.data.datetime.datetime(0),
                            'type': 'buy',
                            'price': current_price,
                            'size': size,
                            'trade_id': f"{self.trade_count}_avg_{self.averaging_count}"
                        })
                        
                        print(f"🔄 Усреднение #{self.averaging_count} ({size} акций)")
                        action_executed_this_bar = True
                elif not self.averaging_enabled and self.position:
                    # Если усреднение отключено и уже есть позиция - игнорируем сигнал покупки
                    print(f"⚠️ Игнорируем сигнал покупки: усреднение отключено, позиция уже есть")
            
            elif action == 'sell':
                if self.position and self.position.size > 0:
                    # Продаем только если есть ДЛИННАЯ позиция (НЕТ ШОРТА!). Закрываем всю позицию.
                    position_size = int(self.position.size)
                    # Используем close() чтобы гарантированно закрыть всю позицию
                    self.close()
                    
                    # Логируем продажу
                    self.trades_log.append({
                        'datetime': self.data.datetime.datetime(0),
                        'type': 'sell',
                        'price': current_price,
                        'size': position_size,
                        'trade_id': self.trade_count
                    })
                    
                    self.initial_buy_done = False
                    self.averaging_count = 0
                    msg = f"🔴 Продажа #{self.trade_count} ({position_size} акций)"
                    print(msg)
                    if self.progress_callback:
                        self.progress_callback(msg)
                    action_executed_this_bar = True
                elif not self.position or self.position.size == 0:
                    # Игнорируем сигнал продажи если нет позиции (НЕТ ШОРТА!)
                    print(f"⚠️ Игнорируем сигнал продажи: нет позиции для продажи (шорт запрещен)")
                else:
                    # Если позиция отрицательная (не должно быть, но на всякий случай)
                    print(f"⚠️ Игнорируем сигнал продажи: позиция {self.position.size} (шорт запрещен)")

def run_json_strategy(
    strategy_config: Dict[str, Any] = None,
    strategy_json: str = None,
    symbol: str = 'SBER@MISX',
    days: int = 30,
    timeframe: str = 'H1',
    initial_cash: float = 10000,
    progress_callback = None,
    data: pd.DataFrame = None
) -> Dict[str, Any]:
    """
    Запускает стратегию из JSON с реальными данными Finam API
    
    Args:
        strategy_config: Словарь с конфигурацией стратегии
        strategy_json: JSON строка со стратегией (альтернатива strategy_config)
        symbol: Тикер инструмента (например, SBER@MISX)
        days: Количество дней для получения данных
        timeframe: Таймфрейм (H1, D, etc.)
        initial_cash: Начальный капитал
        progress_callback: Функция для отправки прогресса
        data: Готовые данные (если переданы, игнорируют API)
    
    Returns:
        Словарь с результатами бэктеста
    """
    
    def emit_progress(message: str):
        """Отправляет сообщение о прогрессе"""
        if progress_callback:
            progress_callback(message)
        else:
            print(message)
    
    # Парсим стратегию
    if strategy_config is None and strategy_json is None:
        return {"error": "Не передана конфигурация стратегии"}
    
    if strategy_config is None:
        try:
            strategy_config = json.loads(strategy_json)
        except json.JSONDecodeError as e:
            return {"error": f"Ошибка парсинга JSON: {e}"}
    
    emit_progress(f"📋 Стратегия: {strategy_config.get('name', 'Unnamed')}")
    
    # Валидируем стратегию
    validation_errors = validate_strategy_config(strategy_config)
    if validation_errors:
        return {"error": f"Ошибки валидации стратегии: {'; '.join(validation_errors)}"}
    
    emit_progress("✅ Стратегия прошла валидацию")
    
    # Создаем движок
    engine = JSONStrategyEngine()
    cerebro = bt.Cerebro()
    
    # Получаем данные
    if data is not None:
        emit_progress(f"📊 Используем переданные данные: {len(data)} баров")
    else:
        emit_progress(f"📊 Получаем данные из Finam API: {symbol} ({timeframe}, {days} дней)")
        
        try:
            data = engine.get_finam_data(symbol=symbol, days=days, timeframe=timeframe)
        except Exception as e:
            return {"error": f"Ошибка получения данных из Finam API: {e}"}
    
    # Проверяем формат данных
    required_columns = ['Open', 'High', 'Low', 'Close', 'Volume']
    if not all(col in data.columns for col in required_columns):
        return {"error": f"Данные должны содержать колонки: {required_columns}"}
    
    print(f"📊 Используем данные: {len(data)} баров")
    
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
    
    # Добавляем стратегию с callback
    cerebro.addstrategy(JSONStrategy, strategy_config=strategy_config, progress_callback=emit_progress)
    
    # Настройки
    cerebro.broker.setcash(initial_cash)
    cerebro.broker.setcommission(commission=0.001)
    
    # Добавляем анализаторы
    cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name='sharpe')
    cerebro.addanalyzer(bt.analyzers.DrawDown, _name='drawdown')
    cerebro.addanalyzer(bt.analyzers.Returns, _name='returns')
    cerebro.addanalyzer(bt.analyzers.TradeAnalyzer, _name='trades')
    
    # Запускаем бэктест
    emit_progress(f"💰 Начальный капитал: ${cerebro.broker.getvalue():.2f}")
    
    try:
        results = cerebro.run()
        emit_progress(f"💰 Финальный капитал: ${cerebro.broker.getvalue():.2f}")
    except ZeroDivisionError as e:
        error_msg = f"Ошибка вычисления индикаторов: деление на ноль. Возможно, данные содержат одинаковые значения или экстремальные цены. Попробуйте другой паттерн данных (ranging, volatile, rsi_test)."
        emit_progress(f"❌ {error_msg}")
        return {"error": error_msg}
    except Exception as e:
        error_msg = f"Ошибка выполнения бэктеста: {str(e)}"
        emit_progress(f"❌ {error_msg}")
        return {"error": error_msg}
    
    # Анализируем результаты
    strat = results[0]
    
    # Безопасно получаем метрики
    sharpe_analysis = strat.analyzers.sharpe.get_analysis()
    sharpe_ratio = sharpe_analysis.get('sharperatio', None)
    
    drawdown_analysis = strat.analyzers.drawdown.get_analysis()
    max_drawdown = drawdown_analysis.get('max', {}).get('drawdown', None)
    
    # Собираем данные для графика
    trades_data = []
    equity_curve = []
    
    # Извлекаем данные сделок из стратегии (если доступны)
    if hasattr(strat, 'trades_log'):
        trades_data = strat.trades_log
    
    # Извлекаем кривую капитала (если доступна)
    if hasattr(strat, 'equity_log'):
        equity_curve = strat.equity_log
    
    results_dict = {
        "status": "success",
        "strategy": strategy_config,  # Добавляем конфигурацию стратегии
        "initial_cash": initial_cash,
        "final_cash": cerebro.broker.getvalue(),
        "total_return": ((cerebro.broker.getvalue() - initial_cash) / initial_cash) * 100,
        "sharpe_ratio": sharpe_ratio if sharpe_ratio is not None else 'N/A',
        "max_drawdown": max_drawdown if max_drawdown is not None else 'N/A',
        "trades": strat.analyzers.trades.get_analysis(),
        "trades_data": trades_data,  # Для графика
        "equity_curve": equity_curve,  # Для графика
        "price_data": data,  # Исходные данные цен
        "total_bars": len(data)  # Количество баров
    }
    
    return results_dict

# Примеры JSON-стратегий для тестирования
RSI_STRATEGY_JSON = """
{
  "strategy": {
    "name": "RSI Averaging Strategy",
    "description": "Покупаем при RSI < 30, усредняем при RSI < 25, продаем при RSI > 70"
  },
  "rules": [
    {
      "id": "initial_buy",
      "action": "buy",
      "condition": {
        "indicator": "rsi",
        "period": 14,
        "operator": "<",
        "value": 30
      }
    },
    {
      "id": "averaging",
      "action": "buy",
      "condition": {
        "indicator": "rsi",
        "period": 14,
        "operator": "<",
        "value": 25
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
      "id": "sell_all",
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
"""

MA_CROSSOVER_JSON = """
{
  "strategy": {
    "name": "Moving Average Crossover",
    "description": "Покупаем при пересечении MA вверх, продаем при пересечении вниз"
  },
  "rules": [
    {
      "id": "buy_crossover",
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
      "id": "sell_crossover",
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
"""

if __name__ == "__main__":
    print("🚀 ТЕСТИРОВАНИЕ JSON-СТРАТЕГИЙ")
    print("=" * 50)
    
    # Тест 1: RSI стратегия
    print("\n1. RSI СТРАТЕГИЯ:")
    print("-" * 30)
    results1 = run_json_strategy(RSI_STRATEGY_JSON)
    print(f"Результат: {results1}")
    
    # Тест 2: MA Crossover стратегия
    print("\n2. MA CROSSOVER СТРАТЕГИЯ:")
    print("-" * 30)
    results2 = run_json_strategy(MA_CROSSOVER_JSON)
    print(f"Результат: {results2}")
    
    print("\n✅ Тестирование завершено!")