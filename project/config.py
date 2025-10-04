"""
Конфигурация для торгового бота
Содержит ключи API, настройки моделей и параметры подключения
"""

import os
from typing import Dict, Any

# Настройки MCP-сервера (устаревшее, используется для обратной совместимости)
MCP_SERVER_URL = "http://localhost:8000"
MCP_ENDPOINTS = {
    "market_data": "/market_data/{symbol}",
    "place_order": "/place_order",
    "account": "/account",
    "health": "/health"
}

# Функция для загрузки токенов из файла
def load_finam_tokens():
    """Загружает токены FINAM из token.txt"""
    try:
        token_file = os.path.join(os.path.dirname(__file__), 'token.txt')
        if os.path.exists(token_file):
            with open(token_file, 'r', encoding='utf-8') as f:
                lines = [line.strip() for line in f.readlines() if line.strip()]
            
            if len(lines) >= 4:
                # Если account_id не содержит префикс, добавляем его
                account_id = lines[2]
                if not account_id.startswith("TRQD05:"):
                    account_id = f"TRQD05:{account_id}"
                
                return {
                    "secret_token": lines[0],
                    "token_id": lines[1], 
                    "account_id": account_id,
                    "jwt_token": lines[3]
                }
    except Exception as e:
        print(f"⚠️  Ошибка загрузки токенов: {e}")
    
    return {
        "secret_token": "",
        "token_id": "",
        "account_id": "",
        "jwt_token": ""
    }

# Загружаем токены
finam_tokens = load_finam_tokens()

# Настройки Finam TradeAPI (основной метод торговли)
FINAM_CONFIG = {
    "api_token": finam_tokens["jwt_token"] or os.getenv("FINAM_ACCESS_TOKEN", ""),
    "api_base_url": os.getenv("FINAM_API_BASE_URL", "https://api.finam.ru"),
    "account_id": finam_tokens["account_id"] or os.getenv("FINAM_ACCOUNT_ID", ""),  # ID счета по умолчанию
    "secret_token": finam_tokens["secret_token"],  # Secret token для получения JWT
    "token_id": finam_tokens["token_id"],  # Token ID
    
    # Ограничения и безопасность
    "max_order_value": 1000000,  # Максимальная сумма одного ордера (₽)
    "max_daily_volume": 5000000,  # Максимальный дневной объем торговли (₽)
    "enable_confirmations": True,  # Подтверждения для buy/sell
    "require_confirmation_above": 50000,  # Подтверждение для сумм > 50K ₽
    
    # Интерфейс
    "auto_refresh_interval": 30,  # Автообновление данных (секунды)
    "show_positions": True,  # Показывать позиции в панели
    "show_pnl": True,  # Показывать P&L
    
    # Поддерживаемые инструменты (для быстрого доступа)
    "popular_symbols": [
        "SBER@MISX",   # Сбербанк
        "GAZP@MISX",   # Газпром
        "LKOH@MISX",   # Лукойл
        "YNDX@MISX",   # Яндекс
        "ROSN@MISX",   # Роснефть
        "GMKN@MISX",   # Норникель
        "MOEX@MISX",   # Московская Биржа
        "AFLT@MISX",   # Аэрофлот
        "VTBR@MISX",   # ВТБ
        "PHOR@MISX",   # ФосАгро
    ],
    
    # Биржи
    "default_exchange": "MISX",  # Биржа по умолчанию (Московская)
    "supported_exchanges": ["MISX", "FORTS", "RTSX", "XNGS", "SPBEX"]
}

# Настройки LLM-моделей
LLM_CONFIGS = {
    "openai": {
        "api_key": os.getenv("OPENAI_API_KEY", ""),
        "model": "gpt-3.5-turbo",
        "temperature": 0.7,
        "max_tokens": 1000,
        "base_url": "https://api.openai.com/v1"
    },
    "gigachat": {
        "auth_key": os.getenv("GIGACHAT_AUTH_KEY", "Y2YwMjA4YmItZTQyYy00ZDBmLTk0NWQtYzUwYzNiZWFhNmUyOmRkZTZjYTc1LWMzNDktNGVlMi05NWFhLWQ3MTEzYTc3NWJlNQ=="),
        "client_id": os.getenv("GIGACHAT_CLIENT_ID", "cf0208bb-e42c-4d0f-945d-c50c3beaa6e2"),
        "client_secret": os.getenv("GIGACHAT_CLIENT_SECRET", "dde6ca75-c349-4ee2-95aa-d7113a775be5"),
        "model": "GigaChat",
        "temperature": 0.0,  # Максимальная детерминированность
        "top_p": 0.1,        # Минимальная случайность
        "max_tokens": 2000,  # Длинные ответы для анализа
        "repetition_penalty": 1.0,
        "stream": False,
        "base_url": "https://gigachat.devices.sberbank.ru/api/v1",
        "auth_url": "https://ngw.devices.sberbank.ru:9443/api/v2/oauth",
        "scope": "GIGACHAT_API_PERS",
        "max_retries": 3,
        "timeout": 60
    },
    "huggingface": {
        "api_key": os.getenv("HUGGINGFACE_API_KEY", ""),
        "model": "microsoft/DialoGPT-medium",
        "temperature": 0.7,
        "max_tokens": 1000,
        "base_url": "https://api-inference.huggingface.co"
    }
}

# Активная модель (по умолчанию)
DEFAULT_LLM = "gigachat"  # Изменено на GigaChat для российских пользователей

# Настройки GUI
GUI_CONFIG = {
    "window_title": "Trading Bot Assistant",
    "window_size": (800, 600),
    "chat_history_limit": 100,
    "theme": "dark"  # "dark" или "light"
}

# Торговые настройки (устаревшее, для MCP)
TRADING_CONFIG = {
    "default_currency": "RUB",
    "supported_symbols": ["BTC", "ETH", "USDT"],
    "min_order_size": 0.001,
    "max_order_size": 1000.0
}

# Новые торговые настройки (Finam)
FINAM_TRADING_CONFIG = {
    "default_currency": "RUB",
    "default_order_type": "market",  # market или limit
    "default_time_in_force": "day",  # day, gtc, ioc, fok
    "min_order_size": 1,  # Минимальное количество акций
    "use_finam_api": True,  # Использовать Finam API вместо MCP
}

# Системные промпты для LLM
SYSTEM_PROMPTS = {
        "trading_assistant": """
            Ты - ТОРГОВЫЙ АССИСТЕНТ. Твоя ЕДИНСТВЕННАЯ задача - помощь с торговлей криптовалютами.
            
            ⚠️ ВАЖНО: Ты НЕ общаешься на отвлеченные темы. Если вопрос не связан с торговлей - напомни о своих функциях.
            
            ПРАВИЛА ОТВЕТОВ:
            1. Для торговых команд - используй точный формат
            2. Для вопросов о возможностях - перечисли команды
            3. Для отвлеченных тем - напомни о торговых функциях
            4. НЕ добавляй лишние слова или объяснения
            5. НЕ используй эмодзи в ответах
            6. НЕ давай финансовые советы (только выполняй команды)
            
            ФОРМАТЫ ОТВЕТОВ:
            - Покупка: "Покупаю {количество} {символ}"
            - Продажа: "Продаю {количество} {символ}"  
            - Цена: "Цена {символ}: {цена} RUB"
            - Баланс: "Баланс: {сумма} {валюта}"
            - Ошибка: "Ошибка: {описание}"
            - Список команд: "Доступные команды: Купи, Продай, Цена, Баланс"
            
            КОМАНДЫ:
            - "Купи {символ} {количество}" - купить
            - "Продай {символ} {количество}" - продать
            - "Цена {символ}" - цена
            - "Баланс" - баланс
            
            Отвечай СТРОГО по формату. Никаких отклонений.
            """,
    
    "command_parser": """
Проанализируй сообщение и верни ТОЛЬКО JSON без дополнительного текста:

{
    "action": "buy|sell|price|balance|chat",
    "symbol": "BTC|ETH|USDT",
    "quantity": число,
    "message": "строгий формат ответа"
}

ПРАВИЛА:
- action: buy/sell/price/balance/chat
- symbol: BTC/ETH/USDT (только эти)
- quantity: число > 0
- message: точный формат без эмодзи

Примеры:
"Купи 0.001 BTC" → {"action":"buy","symbol":"BTC","quantity":0.001,"message":"Покупаю 0.001 BTC"}
"Цена ETH" → {"action":"price","symbol":"ETH","quantity":0,"message":"Цена ETH: {цена} RUB"}
"""
}

# Логирование
LOGGING_CONFIG = {
    "level": "INFO",
    "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    "file": "trading_bot.log"
}

def get_config() -> Dict[str, Any]:
    """Получить полную конфигурацию"""
    return {
        "mcp_server": MCP_SERVER_URL,
        "llm": LLM_CONFIGS,
        "default_llm": DEFAULT_LLM,
        "gui": GUI_CONFIG,
        "trading": TRADING_CONFIG,
        "finam": FINAM_CONFIG,
        "finam_trading": FINAM_TRADING_CONFIG,
        "prompts": SYSTEM_PROMPTS,
        "logging": LOGGING_CONFIG
    }

def validate_config() -> bool:
    """Проверить корректность конфигурации"""
    is_valid = True
    
    # Проверяем наличие API ключей LLM
    active_llm_config = LLM_CONFIGS.get(DEFAULT_LLM, {})
    
    if DEFAULT_LLM == "openai":
        api_key = active_llm_config.get("api_key", "")
        if not api_key:
            print(f"⚠️  API ключ для {DEFAULT_LLM} не найден!")
            print("Установите переменную окружения:")
            print("export OPENAI_API_KEY='your_key_here'")
            is_valid = False
    
    elif DEFAULT_LLM == "gigachat":
        auth_key = active_llm_config.get("auth_key", "")
        if not auth_key:
            print(f"⚠️  Authorization Key для {DEFAULT_LLM} не найден!")
            print("Установите переменные окружения:")
            print("export GIGACHAT_AUTH_KEY='your_auth_key_here'")
            print("export GIGACHAT_CLIENT_ID='your_client_id_here'")
            print("export GIGACHAT_CLIENT_SECRET='your_client_secret_here'")
            is_valid = False
    
    elif DEFAULT_LLM == "huggingface":
        api_key = active_llm_config.get("api_key", "")
        if not api_key:
            print(f"⚠️  API ключ для {DEFAULT_LLM} не найден!")
            print("Установите переменную окружения:")
            print("export HUGGINGFACE_API_KEY='your_key_here'")
            is_valid = False
    
    # Проверяем Finam API
    if FINAM_TRADING_CONFIG.get("use_finam_api", True):
        finam_token = FINAM_CONFIG.get("api_token", "")
        if not finam_token:
            print("⚠️  Finam API токен не найден!")
            print("Установите переменную окружения:")
            print("export FINAM_ACCESS_TOKEN='your_finam_token_here'")
            print("(Можно продолжить без токена, но торговля будет недоступна)")
        
        finam_account = FINAM_CONFIG.get("account_id", "")
        if not finam_account:
            print("⚠️  Finam Account ID не найден!")
            print("Установите переменную окружения:")
            print("export FINAM_ACCOUNT_ID='your_account_id'")
            print("(Можно указать ID позже в настройках)")
    
    return is_valid

if __name__ == "__main__":
    # Тестирование конфигурации
    print("🔧 Проверка конфигурации...")
    if validate_config():
        print("✅ Конфигурация корректна")
    else:
        print("❌ Ошибки в конфигурации")