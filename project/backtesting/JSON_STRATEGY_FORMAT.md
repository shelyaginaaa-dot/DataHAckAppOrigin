# 📋 JSON Strategy Format - Полная Документация

## 🎯 Общая Структура

```json
{
  "name": "Название стратегии",
  "description": "Описание стратегии",
  "rules": [
    {
      "action": "buy" | "sell",
      "conditions": [...],
      "filters": [...],
      "logic": "AND" | "OR"
    }
  ]
}
```

---

## 📊 1. ДОСТУПНЫЕ ИНДИКАТОРЫ

### 1.1 RSI (Relative Strength Index)
```json
{
  "indicator": "rsi",
  "period": 14,
  "operator": ">",
  "value": 70
}
```
- **Диапазон**: 0-100
- **Периоды**: любой (по умолчанию 14)
- **Операторы**: `<`, `>`, `<=`, `>=`, `==`, `!=`
- **Использование**: перекупленность/перепроданность

### 1.2 MA (Simple Moving Average)
```json
{
  "indicator": "ma",
  "period": 20,
  "operator": ">",
  "value": 100.5
}
```
- **Диапазон**: цена
- **Периоды**: любой (по умолчанию 20)
- **Операторы**: `<`, `>`, `<=`, `>=`, `==`, `!=`
- **Использование**: тренд, поддержка/сопротивление

### 1.3 EMA (Exponential Moving Average)
```json
{
  "indicator": "ema",
  "period": 20,
  "operator": "<",
  "value": 105.0
}
```
- **Диапазон**: цена
- **Периоды**: любой (по умолчанию 20)
- **Операторы**: `<`, `>`, `<=`, `>=`, `==`, `!=`
- **Использование**: быстрее реагирует на изменения, чем MA

### 1.4 CROSSOVER (Пересечение MA)
```json
{
  "indicator": "crossover",
  "fast_period": 10,
  "slow_period": 20,
  "operator": "crosses_up"
}
```
- **Диапазон**: -1, 0, 1 (сигнал)
- **Операторы**: 
  - `crosses_up` - быстрая MA пересекает медленную снизу вверх (бычий сигнал)
  - `crosses_down` - быстрая MA пересекает медленную сверху вниз (медвежий сигнал)
  - `>` 0 - быстрая выше медленной
  - `<` 0 - быстрая ниже медленной
- **Использование**: смена тренда

### 1.5 VOLUME (Объём)
```json
{
  "indicator": "volume",
  "operator": ">",
  "value": 1000000
}
```
- **Диапазон**: абсолютные значения
- **Операторы**: `<`, `>`, `<=`, `>=`, `==`, `!=`
- **Использование**: подтверждение движений

### 1.6 VOLUME_SMA (Средний объём)
```json
{
  "indicator": "volume_sma",
  "period": 20,
  "operator": ">",
  "value": 1500000
}
```
```json
{
  "indicator": "volume",
  "operator": ">",
  "value": "volume_sma"
}
```
- **Диапазон**: абсолютные значения
- **Периоды**: любой (по умолчанию 20)
- **Операторы**: `<`, `>`, `<=`, `>=`
- **Использование**: сравнение текущего объёма со средним

### 1.7 ATR (Average True Range)
```json
{
  "indicator": "atr",
  "period": 14,
  "operator": ">",
  "value": 2.5
}
```
- **Диапазон**: абсолютные значения (волатильность)
- **Периоды**: любой (по умолчанию 14)
- **Операторы**: `<`, `>`, `<=`, `>=`
- **Использование**: измерение волатильности, стоп-лоссы

### 1.8 BOLLINGER BANDS
```json
{
  "indicator": "bb_upper",
  "period": 20,
  "operator": "<",
  "value": 105.0
}
```
```json
{
  "indicator": "bb_lower",
  "period": 20,
  "operator": ">",
  "value": 95.0
}
```
- **Индикаторы**: `bb_upper` (верхняя), `bb_lower` (нижняя)
- **Периоды**: любой (по умолчанию 20)
- **Операторы**: `<`, `>`, `<=`, `>=`
- **Использование**: перекупленность/перепроданность, волатильность

### 1.9 MACD (Moving Average Convergence Divergence)
```json
{
  "indicator": "macd",
  "operator": ">",
  "value": 0
}
```
- **Диапазон**: осциллятор (может быть положительным/отрицательным)
- **Параметры**: fast=12, slow=26, signal=9 (фиксированные)
- **Операторы**: `<`, `>`, `<=`, `>=`, `==`
- **Использование**: тренд, моментум

### 1.10 ADX (Average Directional Index)
```json
{
  "indicator": "adx",
  "period": 14,
  "operator": ">",
  "value": 25
}
```
- **Диапазон**: 0-100
- **Периоды**: любой (по умолчанию 14)
- **Операторы**: `<`, `>`, `<=`, `>=`
- **Использование**: сила тренда (>25 = сильный тренд)

---

## 🔧 2. ОПЕРАТОРЫ СРАВНЕНИЯ

| Оператор | Описание | Пример |
|----------|----------|--------|
| `<` | Меньше | `rsi < 30` |
| `>` | Больше | `rsi > 70` |
| `<=` | Меньше или равно | `adx <= 25` |
| `>=` | Больше или равно | `adx >= 25` |
| `==` | Равно | `macd == 0` |
| `!=` | Не равно | `volume != 0` |
| `crosses_up` | Пересечение вверх | `crossover crosses_up` |
| `crosses_down` | Пересечение вниз | `crossover crosses_down` |

---

## 🎲 3. ЛОГИКА УСЛОВИЙ

### 3.1 AND (все условия должны выполняться)
```json
{
  "action": "buy",
  "logic": "AND",
  "conditions": [
    {
      "indicator": "rsi",
      "period": 14,
      "operator": "<",
      "value": 30
    },
    {
      "indicator": "ma",
      "period": 20,
      "operator": ">",
      "value": 100
    }
  ]
}
```

### 3.2 OR (хотя бы одно условие должно выполняться)
```json
{
  "action": "buy",
  "logic": "OR",
  "conditions": [
    {
      "indicator": "rsi",
      "period": 14,
      "operator": "<",
      "value": 20
    },
    {
      "indicator": "bb_lower",
      "period": 20,
      "operator": ">",
      "value": 95.0
    }
  ]
}
```

### 3.3 ВЛОЖЕННЫЕ ГРУППЫ (сложная логика)
```json
{
  "action": "buy",
  "logic": "AND",
  "conditions": [
    {
      "logic": "OR",
      "conditions": [
        {
          "indicator": "rsi",
          "period": 14,
          "operator": "<",
          "value": 30
        },
        {
          "indicator": "bb_lower",
          "period": 20,
          "operator": ">",
          "value": 95.0
        }
      ]
    },
    {
      "indicator": "volume",
      "operator": ">",
      "value": "volume_sma"
    }
  ]
}
```

---

## 🚦 4. ФИЛЬТРЫ

Фильтры - это дополнительные условия, которые ВСЕГДА проверяются с логикой AND.
Они используются для исключения ложных сигналов.

```json
{
  "action": "buy",
  "conditions": [
    {
      "indicator": "rsi",
      "period": 14,
      "operator": "<",
      "value": 30
    }
  ],
  "filters": [
    {
      "indicator": "adx",
      "period": 14,
      "operator": ">",
      "value": 25
    },
    {
      "indicator": "volume",
      "operator": ">",
      "value": "volume_sma"
    }
  ]
}
```

**Результат**: Покупка произойдёт ТОЛЬКО если:
- RSI < 30 **И**
- ADX > 25 **И**
- Текущий объём > среднего объёма

---

## 📝 5. ПРИМЕРЫ СТРАТЕГИЙ

### 5.1 Простая стратегия (RSI)
```json
{
  "name": "Simple RSI Strategy",
  "description": "Покупка при RSI < 30, продажа при RSI > 70",
  "rules": [
    {
      "action": "buy",
      "conditions": [
        {
          "indicator": "rsi",
          "period": 14,
          "operator": "<",
          "value": 30
        }
      ]
    },
    {
      "action": "sell",
      "conditions": [
        {
          "indicator": "rsi",
          "period": 14,
          "operator": ">",
          "value": 70
        }
      ]
    }
  ]
}
```

### 5.2 Стратегия с пересечением MA
```json
{
  "name": "MA Crossover Strategy",
  "description": "Покупка при пересечении EMA(10) выше EMA(20)",
  "rules": [
    {
      "action": "buy",
      "conditions": [
        {
          "indicator": "crossover",
          "fast_period": 10,
          "slow_period": 20,
          "operator": "crosses_up"
        }
      ],
      "filters": [
        {
          "indicator": "volume",
          "operator": ">",
          "value": "volume_sma"
        }
      ]
    },
    {
      "action": "sell",
      "conditions": [
        {
          "indicator": "crossover",
          "fast_period": 10,
          "slow_period": 20,
          "operator": "crosses_down"
        }
      ]
    }
  ]
}
```

### 5.3 Сложная стратегия (RSI + BB + Volume)
```json
{
  "name": "RSI + Bollinger + Volume",
  "description": "Многофакторная стратегия",
  "rules": [
    {
      "action": "buy",
      "logic": "AND",
      "conditions": [
        {
          "logic": "OR",
          "conditions": [
            {
              "indicator": "rsi",
              "period": 14,
              "operator": "<",
              "value": 30
            },
            {
              "indicator": "bb_lower",
              "period": 20,
              "operator": ">",
              "value": 95.0
            }
          ]
        }
      ],
      "filters": [
        {
          "indicator": "volume",
          "operator": ">",
          "value": "volume_sma"
        },
        {
          "indicator": "adx",
          "period": 14,
          "operator": ">",
          "value": 25
        }
      ]
    },
    {
      "action": "sell",
      "logic": "OR",
      "conditions": [
        {
          "indicator": "rsi",
          "period": 14,
          "operator": ">",
          "value": 70
        },
        {
          "indicator": "bb_upper",
          "period": 20,
          "operator": "<",
          "value": 105.0
        }
      ]
    }
  ]
}
```

### 5.4 Трендовая стратегия (MA + ADX + MACD)
```json
{
  "name": "Trend Following",
  "description": "Следование за трендом с подтверждением",
  "rules": [
    {
      "action": "buy",
      "logic": "AND",
      "conditions": [
        {
          "indicator": "crossover",
          "fast_period": 10,
          "slow_period": 30,
          "operator": "crosses_up"
        },
        {
          "indicator": "macd",
          "operator": ">",
          "value": 0
        }
      ],
      "filters": [
        {
          "indicator": "adx",
          "period": 14,
          "operator": ">",
          "value": 25
        },
        {
          "indicator": "atr",
          "period": 14,
          "operator": ">",
          "value": 2.0
        }
      ]
    },
    {
      "action": "sell",
      "conditions": [
        {
          "indicator": "crossover",
          "fast_period": 10,
          "slow_period": 30,
          "operator": "crosses_down"
        }
      ]
    }
  ]
}
```

---

## 🚀 6. КАК ИСПОЛЬЗОВАТЬ

### 6.1 Запуск через Python
```python
from json_strategy_engine import JSONStrategyEngine, run_json_strategy

# Вариант 1: Использовать готовый JSON
strategy_json = {
    "name": "My Strategy",
    "rules": [...]
}

results = run_json_strategy(
    strategy_config=strategy_json,
    data_source='yahoo',
    symbol='AAPL',
    start_date='2020-01-01',
    end_date='2023-12-31'
)

# Вариант 2: Загрузить из файла
import json
with open('my_strategy.json', 'r') as f:
    strategy_json = json.load(f)

results = run_json_strategy(strategy_config=strategy_json, ...)
```

### 6.2 Источники данных
```python
# Yahoo Finance
results = run_json_strategy(
    strategy_config=strategy,
    data_source='yahoo',
    symbol='AAPL'
)

# Pandas DataFrame
import pandas as pd
df = pd.read_csv('data.csv', index_col=0, parse_dates=True)
results = run_json_strategy(
    strategy_config=strategy,
    data_source='dataframe',
    dataframe=df
)

# CSV файл
results = run_json_strategy(
    strategy_config=strategy,
    data_source='csv',
    csv_file='data.csv'
)

# Синтетические данные
results = run_json_strategy(
    strategy_config=strategy,
    data_source='synthetic',
    pattern='trending',  # 'trending', 'ranging', 'volatile', 'rsi_test'
    days=100
)
```

---

## ⚠️ 7. ВАЖНЫЕ ОСОБЕННОСТИ

### 7.1 Разогрев (Warmup)
- **Автоматический**: Движок автоматически определяет минимальное количество баров для разогрева
- **Расчёт**: Максимальный период из всех индикаторов + 5 баров запаса
- **Пример**: Если используется RSI(14) и MA(30), разогрев = 30 + 5 = 35 баров
- **Торговля начинается**: Только после завершения разогрева

### 7.2 Проверка NaN
- **Автоматическая**: Все условия проверяются на наличие NaN значений
- **Пропуск**: Условия с NaN автоматически пропускаются (не выполняются)

### 7.3 Логика выполнения
1. Проверка разогрева (достаточно ли баров?)
2. Проверка NaN для всех индикаторов в условиях
3. Проверка основных условий (с учётом logic: AND/OR)
4. Проверка фильтров (всегда AND)
5. Выполнение действия (buy/sell)

### 7.4 Ограничения
- **Одна позиция**: По умолчанию стратегия работает с одной позицией
- **Нет усреднения**: Докупка не поддерживается (можно добавить в будущем)
- **Фиксированный размер**: 1 контракт/акция (можно настроить через cerebro)

---

## 🎨 8. СОВЕТЫ ПО СОЗДАНИЮ СТРАТЕГИЙ

### ✅ Хорошие практики:
1. **Используйте фильтры** для отсева ложных сигналов
2. **Комбинируйте индикаторы** разных типов (тренд + моментум + объём)
3. **Проверяйте волатильность** (ATR, BB) перед входом
4. **Подтверждайте объёмом** важные сигналы
5. **Тестируйте на разных периодах** и инструментах

### ❌ Чего избегать:
1. **Слишком много условий** (перефиттинг)
2. **Противоречивые сигналы** (RSI < 30 AND RSI > 70 - невозможно)
3. **Игнорирование тренда** (торговля против ADX)
4. **Отсутствие фильтров** (много ложных сигналов)

---

## 📞 ПОДДЕРЖКА

Для вопросов и предложений обращайтесь к документации Backtrader:
- https://www.backtrader.com/docu/
- https://www.backtrader.com/docu/indautoref/

**Версия документации**: 1.0
**Дата**: Октябрь 2025
