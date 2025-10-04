## Finam LLM Backtesting & Trading GUI (RU)

Публичный демо‑проект: преобразует текстовые описания стратегий в строгий JSON, получает реальные свечи из Finam TradeAPI и запускает бэктест в GUI (PySide6). Переменные окружения не требуются — используется локальный файл с ключами.

### Структура проекта
```
.
├─ project/
│  ├─ run_with_keys.py         # Запуск GUI, подхватывает ключи из pass_.py
│  ├─ run_finam_gui.py         # Точка входа GUI (используется run_with_keys.py)
│  ├─ gui_finam.py             # Основной GUI (PySide6)
│  ├─ backtesting/
│  │  ├─ text_to_strategy.py   # Конвертер LLM → JSON стратегии
│  │  ├─ STRATEGY_CONVERSION_PROMPT.txt
│  │  └─ json_strategy_engine.py # Исполнение в Backtrader (без шорта; 1 действие/бар)
│  ├─ finam_api_integration.py # Обёртка клиента Finam API
│  ├─ finam_api/               # Низкоуровневые помощники Finam
│  ├─ requirements.txt         # Зависимости Python
│  ├─ pass_.py                 # ВАШИ локальные ключи (в .gitignore)
│  └─ pass_example.py          # Шаблон для создания pass_.py
└─ finam-x-hse-trade-ai-hack-trader/
   └─ вспомогательные утилиты/промпты из ранних итераций
```

### Требования
- Windows 10/11 или Linux/macOS
- Python 3.10+

### Быстрый старт (Windows PowerShell)
1) Установка зависимостей
```
cd project
pip install -r requirements.txt
```
2) Ключи и токены
```
copy pass_example.py pass_.py
# Откройте pass_.py и заполните:
# - FINAM_ACCESS_TOKEN (Secret Token для обмена на JWT)
# - FINAM_ACCOUNT_ID   (например TRQD05:385123)
# - OPENROUTER_API_KEY (рекомендуется) или ваш ключ другой LLM
```
3) Запуск GUI
```
python run_with_keys.py
```

Переменные окружения не нужны: `run_with_keys.py` импортирует `pass_.py` и выставляет всё в процессе.

### Как формулировать стратегию в GUI
- Используйте ТОЛЬКО разрешённые индикаторы: RSI, MA, EMA, CROSSOVER, VOLUME, VOLUME_SMA, ATR, BB, MACD, ADX
- Количество действий строго 2–3: обязательны buy и sell; усреднение (доп. buy) — опционально
- В каждом правиле обязательно указать: индикатор, оператор (<, >, <=, >=, ==, !=, crosses_up, crosses_down) и порог(и)
- Данные берутся только из Finam API (синтетических данных нет)
- Правила движка:
  - Шорт запрещён: sell только если позиция > 0
  - Продажа закрывает всю текущую длинную позицию (`close()`)
  - Не более одного действия на бар

Примеры:
- «покупай когда RSI < 30, продавай когда RSI > 70»
- «покупай при пересечении EMA(10) вверх EMA(20), продавай при пересечении вниз»

### Где основной код
- Бэктест и логика стратегий: `project/backtesting`
- GUI: `project/gui_finam.py`
- Запуск с ключами: `project/run_with_keys.py`

### Где главный промпт для сдачи и скрипт сабмишна
- "Промпт для сдачи": `finam-x-hse-trade-ai-hack-trader/enhanced_prompt_fixed.txt` (копия основного большого промпта; ориентир ≈600 строк).
- Скрипт, который использует промпт и формирует submission (через GPT‑4o): `finam-x-hse-trade-ai-hack-trader/generate_gpt4o_submission.py`. Он:
  - загружает промпт из `finam-x-hse-trade-ai-hack-trader/enhanced_prompt_fixed.txt`
  - читает тестовый набор `finam-x-hse-trade-ai-hack-trader/data/processed/test.csv`
  - вызывает GPT‑4o и генерирует ответы
  - сохраняет результат в `finam-x-hse-trade-ai-hack-trader/data/processed/submission_gpt4o.csv`

Быстрый запуск сабмишна:
```
python finam-x-hse-trade-ai-hack-trader/generate_gpt4o_submission.py
```
Требуются валидные ключи GigaChat в самом скрипте или передача их альтернативным способом.

### Ключи и безопасность
- Не коммитьте `project/pass_.py` (он в `.gitignore`)
- Для форков используйте шаблон `project/pass_example.py`

### Подсказки/неполадки
- Настройка Finam: `project/FINAM_ACCOUNT_SETUP.md`, `project/FINAM_TROUBLESHOOTING.md`
- Если видите «стратегия отклонена» — проверьте, что есть buy и sell, индикаторы из списка, операторы и пороги указаны явно
- В PowerShell нельзя использовать `&&`; выполняйте команды построчно

### Лицензия
MIT (или укажите нужную)

