"""
Клиент для работы с Finam TradeAPI
Адаптированный из finam-x-hse-trade-ai-hack-trader для торгового бота

Документация API: https://tradeapi.finam.ru/
"""

import os
import logging
from typing import Any, Dict, List, Optional

import requests

logger = logging.getLogger(__name__)


class FinamAPIClient:
    """
    Клиент для взаимодействия с Finam TradeAPI
    
    Поддерживаемые операции:
    - Рыночные данные: котировки, свечи, стакан
    - Управление счетом: баланс, позиции
    - Ордера: создание, отмена, получение списка
    - Инструменты: поиск, информация
    """

    def __init__(self, access_token: str | None = None, base_url: str | None = None) -> None:
        """
        Инициализация клиента
        
        Args:
            access_token: Токен доступа к API (из переменной окружения FINAM_ACCESS_TOKEN)
            base_url: Базовый URL API (по умолчанию https://api.finam.ru)
        """
        self.access_token = access_token or os.getenv("FINAM_ACCESS_TOKEN", "")
        self.base_url = base_url or os.getenv("FINAM_API_BASE_URL", "https://api.finam.ru")
        self.session = requests.Session()
        
        if self.access_token:
            self.session.headers.update({
                "Authorization": self.access_token,  # БЕЗ "Bearer " для FINAM API
                "Content-Type": "application/json",
            })
            logger.info(f"✅ Finam API клиент инициализирован (токен: {self.access_token[:10]}...)")
        else:
            logger.warning("⚠️  Finam API токен не установлен!")
    
    def execute_request(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        """
        Выполнить HTTP запрос к Finam TradeAPI
        
        Args:
            method: HTTP метод (GET, POST, DELETE и т.д.)
            path: Путь API (например, /v1/instruments/SBER@MISX/quotes/latest)
            **kwargs: Дополнительные параметры для requests
        
        Returns:
            Ответ API в виде словаря
        
        Raises:
            requests.HTTPError: Если запрос завершился с ошибкой
        """
        url = f"{self.base_url}{path}"
        
        try:
            logger.debug(f"🌐 {method} {url}")
            response = self.session.request(method, url, timeout=30, **kwargs)
            response.raise_for_status()
            
            # Если ответ пустой (например, для DELETE)
            if not response.content:
                return {"status": "success", "message": "Operation completed"}
            
            result = response.json()
            logger.debug(f"✅ Ответ получен: {len(str(result))} байт")
            return result
        
        except requests.exceptions.HTTPError as e:
            # Пытаемся извлечь детали ошибки из ответа
            error_detail = {
                "error": str(e), 
                "status_code": e.response.status_code if e.response else None
            }
            
            try:
                if e.response and e.response.content:
                    error_detail["details"] = e.response.json()
            except Exception:
                error_detail["details"] = e.response.text if e.response else None
            
            logger.error(f"❌ HTTP ошибка: {error_detail}")
            return error_detail
        
        except Exception as e:
            logger.error(f"❌ Ошибка запроса: {e}")
            return {"error": str(e), "type": type(e).__name__}
    
    # ========== РЫНОЧНЫЕ ДАННЫЕ ==========
    
    def get_quote(self, symbol: str) -> Dict[str, Any]:
        """
        Получить последнюю котировку инструмента
        
        Args:
            symbol: Символ инструмента (например, SBER@MISX)
        
        Returns:
            {
                "symbol": "SBER@MISX",
                "last": 250.50,
                "bid": 250.45,
                "ask": 250.55,
                "change": 2.5,
                "volume": 1000000,
                ...
            }
        """
        logger.info(f"📊 Получение котировки: {symbol}")
        return self.execute_request("GET", f"/v1/instruments/{symbol}/quotes/latest")
    
    def get_orderbook(self, symbol: str, depth: int = 10) -> Dict[str, Any]:
        """
        Получить биржевой стакан
        
        Args:
            symbol: Символ инструмента
            depth: Глубина стакана (по умолчанию 10)
        
        Returns:
            {
                "bids": [{"price": 250.45, "volume": 100}, ...],
                "asks": [{"price": 250.55, "volume": 150}, ...]
            }
        """
        logger.info(f"📈 Получение стакана: {symbol} (depth={depth})")
        return self.execute_request("GET", f"/v1/instruments/{symbol}/orderbook", params={"depth": depth})
    
    def get_candles(
        self, 
        symbol: str, 
        timeframe: str = "D", 
        start: str | None = None, 
        end: str | None = None,
        limit: int | None = None
    ) -> Dict[str, Any]:
        """
        Получить исторические свечи
        
        Args:
            symbol: Символ инструмента
            timeframe: Таймфрейм (M1, M5, M15, M30, H1, H4, D, W, MN)
            start: Начало периода (ISO 8601: 2023-01-01T00:00:00Z)
            end: Конец периода
            limit: Максимальное количество свечей
        
        Returns:
            {
                "candles": [
                    {
                        "timestamp": "2023-01-01T00:00:00Z",
                        "open": 250.0,
                        "high": 252.5,
                        "low": 249.0,
                        "close": 251.0,
                        "volume": 100000
                    },
                    ...
                ]
            }
        """
        logger.info(f"📊 Получение свечей: {symbol} ({timeframe})")
        params = {"timeframe": timeframe}
        if start:
            params["interval.start_time"] = start
        if end:
            params["interval.end_time"] = end
        if limit:
            params["limit"] = limit
        return self.execute_request("GET", f"/v1/instruments/{symbol}/bars", params=params)
    
    def get_trades_latest(self, symbol: str, limit: int = 50) -> Dict[str, Any]:
        """
        Получить ленту последних сделок
        
        Args:
            symbol: Символ инструмента
            limit: Количество сделок (по умолчанию 50)
        
        Returns:
            {
                "trades": [
                    {"price": 250.5, "volume": 100, "timestamp": "...", "side": "buy"},
                    ...
                ]
            }
        """
        logger.info(f"📋 Получение ленты сделок: {symbol}")
        return self.execute_request("GET", f"/v1/instruments/{symbol}/trades/latest", params={"limit": limit})
    
    # ========== ИНСТРУМЕНТЫ ==========
    
    def get_assets(self, query: str | None = None) -> Dict[str, Any]:
        """
        Поиск инструментов
        
        Args:
            query: Поисковой запрос (тикер или название)
        
        Returns:
            {
                "assets": [
                    {
                        "symbol": "SBER@MISX",
                        "name": "Сбербанк",
                        "isin": "RU0009029540",
                        "type": "stock",
                        ...
                    },
                    ...
                ]
            }
        """
        logger.info(f"🔍 Поиск инструментов: {query or 'все'}")
        params = {"query": query} if query else {}
        return self.execute_request("GET", "/v1/assets", params=params)
    
    def get_asset_info(self, symbol: str) -> Dict[str, Any]:
        """
        Получить информацию об инструменте
        
        Args:
            symbol: Символ инструмента
        
        Returns:
            {
                "symbol": "SBER@MISX",
                "name": "Сбербанк",
                "isin": "RU0009029540",
                "type": "stock",
                "lot_size": 10,
                "min_step": 0.01,
                ...
            }
        """
        logger.info(f"ℹ️  Получение информации об инструменте: {symbol}")
        return self.execute_request("GET", f"/v1/assets/{symbol}")
    
    def get_asset_params(self, symbol: str, account_id: str | None = None) -> Dict[str, Any]:
        """
        Получить параметры торговли инструментом
        
        Args:
            symbol: Символ инструмента
            account_id: ID счета (опционально)
        
        Returns:
            {
                "long_risk_rate": 0.15,
                "short_risk_rate": 0.20,
                "longable": true,
                "shortable": false,
                ...
            }
        """
        logger.info(f"⚙️  Получение параметров: {symbol}")
        params = {"account_id": account_id} if account_id else {}
        return self.execute_request("GET", f"/v1/assets/{symbol}/params", params=params)
    
    def get_asset_schedule(self, symbol: str) -> Dict[str, Any]:
        """
        Получить расписание торгов
        
        Args:
            symbol: Символ инструмента
        
        Returns:
            {
                "sessions": [
                    {"type": "main", "start": "10:00", "end": "18:40"},
                    {"type": "evening", "start": "19:00", "end": "23:50"}
                ]
            }
        """
        logger.info(f"🕐 Получение расписания: {symbol}")
        return self.execute_request("GET", f"/v1/assets/{symbol}/schedule")
    
    # ========== СЧЕТА ==========
    
    def get_account(self, account_id: str) -> Dict[str, Any]:
        """
        Получить информацию о счете
        
        Args:
            account_id: ID счета
        
        Returns:
            {
                "account_id": "ACC-001-A",
                "equity": 105250.50,
                "cash": 100000.00,
                "available_cash": 95000.00,
                "positions": [
                    {
                        "symbol": "SBER@MISX",
                        "quantity": 10,
                        "avg_price": 250.00,
                        "current_price": 250.50,
                        "unrealized_pnl": 5.00
                    },
                    ...
                ],
                "unrealized_pnl": 250.50
            }
        """
        logger.info(f"💼 Получение информации о счете: {account_id}")
        return self.execute_request("GET", f"/v1/accounts/{account_id}")
    
    def get_positions(self, account_id: str) -> List[Dict[str, Any]]:
        """
        Получить открытые позиции
        
        Args:
            account_id: ID счета
        
        Returns:
            [
                {
                    "symbol": "SBER@MISX",
                    "quantity": 10,
                    "avg_price": 250.00,
                    "current_price": 250.50,
                    "unrealized_pnl": 5.00
                },
                ...
            ]
        """
        logger.info(f"📊 Получение позиций: {account_id}")
        account_data = self.get_account(account_id)
        return account_data.get("positions", [])
    
    # ========== ОРДЕРА ==========
    
    def get_orders(self, account_id: str, status: str | None = None) -> Dict[str, Any]:
        """
        Получить список ордеров
        
        Args:
            account_id: ID счета
            status: Статус ордеров (игнорируется, API возвращает все ордера)
        
        Returns:
            {
                "orders": [
                    {
                        "order_id": "ORD123456",
                        "symbol": "SBER@MISX",
                        "side": "buy",
                        "quantity": 10,
                        "price": 250.00,
                        "status": "active",
                        "filled_qty": 0
                    },
                    ...
                ]
            }
        """
        logger.info(f"📋 Получение ордеров: {account_id}")
        # Согласно официальной документации, запрос без параметров
        return self.execute_request("GET", f"/v1/accounts/{account_id}/orders")
    
    def get_order(self, account_id: str, order_id: str) -> Dict[str, Any]:
        """
        Получить информацию об ордере
        
        Args:
            account_id: ID счета
            order_id: ID ордера
        
        Returns:
            {
                "order_id": "ORD123456",
                "symbol": "SBER@MISX",
                "side": "buy",
                "quantity": 10,
                "price": 250.00,
                "status": "filled",
                "filled_qty": 10,
                "avg_fill_price": 250.05
            }
        """
        logger.info(f"📄 Получение ордера: {order_id}")
        return self.execute_request("GET", f"/v1/accounts/{account_id}/orders/{order_id}")
    
    def create_order(self, account_id: str, order_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Создать новый ордер
        
        Args:
            account_id: ID счета
            order_data: Данные ордера
                {
                    "symbol": "SBER@MISX",
                    "side": "buy" | "sell",
                    "quantity": 10,
                    "type": "market" | "limit",
                    "price": 250.00 (для limit),
                    "time_in_force": "day" | "gtc" | "ioc" | "fok"
                }
        
        Returns:
            {
                "order_id": "ORD123456",
                "status": "active",
                "message": "Order created successfully"
            }
        """
        logger.info(f"🛒 Создание ордера: {order_data.get('side')} {order_data.get('quantity')} {order_data.get('symbol')}")
        return self.execute_request("POST", f"/v1/accounts/{account_id}/orders", json=order_data)
    
    def cancel_order(self, account_id: str, order_id: str) -> Dict[str, Any]:
        """
        Отменить ордер
        
        Args:
            account_id: ID счета
            order_id: ID ордера
        
        Returns:
            {
                "status": "success",
                "message": "Order cancelled successfully"
            }
        """
        logger.info(f"❌ Отмена ордера: {order_id}")
        return self.execute_request("DELETE", f"/v1/accounts/{account_id}/orders/{order_id}")
    
    # ========== ИСТОРИЯ ==========
    
    def get_trades(
        self, 
        account_id: str, 
        start: str | None = None, 
        end: str | None = None,
        limit: int | None = None
    ) -> Dict[str, Any]:
        """
        Получить историю сделок
        
        Args:
            account_id: ID счета
            start: Начало периода
            end: Конец периода
            limit: Максимальное количество сделок
        
        Returns:
            {
                "trades": [
                    {
                        "trade_id": "TRD123456",
                        "order_id": "ORD123456",
                        "symbol": "SBER@MISX",
                        "side": "buy",
                        "quantity": 10,
                        "price": 250.05,
                        "timestamp": "2023-10-04T10:30:00Z"
                    },
                    ...
                ]
            }
        """
        logger.info(f"📜 Получение истории сделок: {account_id}")
        params = {}
        if start:
            params["interval.start_time"] = start
        if end:
            params["interval.end_time"] = end
        if limit:
            params["limit"] = limit
        return self.execute_request("GET", f"/v1/accounts/{account_id}/trades", params=params)
    
    def get_transactions(
        self, 
        account_id: str, 
        start: str | None = None, 
        end: str | None = None,
        limit: int | None = None
    ) -> Dict[str, Any]:
        """
        Получить транзакции по счету
        
        Args:
            account_id: ID счета
            start: Начало периода
            end: Конец периода
            limit: Максимальное количество транзакций
        
        Returns:
            {
                "transactions": [
                    {
                        "transaction_id": "TXN123456",
                        "type": "deposit" | "withdrawal" | "commission" | "tax",
                        "amount": 1000.00,
                        "timestamp": "2023-10-04T10:30:00Z",
                        "description": "Пополнение счета"
                    },
                    ...
                ]
            }
        """
        logger.info(f"💳 Получение транзакций: {account_id}")
        params = {}
        if start:
            params["interval.start_time"] = start
        if end:
            params["interval.end_time"] = end
        if limit:
            params["limit"] = limit
        return self.execute_request("GET", f"/v1/accounts/{account_id}/transactions", params=params)
    
    # ========== СЕССИИ ==========
    
    def get_session_details(self) -> Dict[str, Any]:
        """
        Получить детали текущей сессии
        
        Returns:
            {
                "access_rights": ["trading", "market_data"],
                "token_expires_at": "2023-10-05T10:00:00Z",
                "accounts": ["ACC-001-A", "ACC-002-B"]
            }
        """
        logger.info("🔐 Получение деталей сессии")
        return self.execute_request("POST", "/v1/sessions/details")
    
    # ========== ВСПОМОГАТЕЛЬНЫЕ МЕТОДЫ ==========
    
    def is_connected(self) -> bool:
        """
        Проверить подключение к API
        
        Returns:
            True если подключение работает
        """
        try:
            result = self.get_session_details()
            return "error" not in result
        except Exception as e:
            logger.error(f"❌ Ошибка подключения: {e}")
            return False
    
    def format_symbol(self, ticker: str, exchange: str = "MISX") -> str:
        """
        Форматировать символ в формат API
        
        Args:
            ticker: Тикер (SBER, GAZP, ...)
            exchange: Биржа (MISX, FORTS, RTSX, ...)
        
        Returns:
            Символ в формате TICKER@EXCHANGE (например, SBER@MISX)
        """
        ticker = ticker.upper().strip()
        exchange = exchange.upper().strip()
        
        # Если уже в формате TICKER@EXCHANGE
        if "@" in ticker:
            return ticker
        
        return f"{ticker}@{exchange}"
    
    def parse_symbol(self, symbol: str) -> tuple[str, str]:
        """
        Разобрать символ на тикер и биржу
        
        Args:
            symbol: Символ (SBER@MISX или SBER)
        
        Returns:
            (ticker, exchange) например ("SBER", "MISX")
        """
        if "@" in symbol:
            ticker, exchange = symbol.split("@", 1)
            return ticker.upper().strip(), exchange.upper().strip()
        else:
            return symbol.upper().strip(), "MISX"


# Пример использования
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    # Создаём клиент
    client = FinamAPIClient()
    
    # Проверяем подключение
    if client.is_connected():
        print("✅ Подключение к Finam API успешно!")
        
        # Получаем детали сессии
        session = client.get_session_details()
        print(f"📊 Сессия: {session}")
    else:
        print("❌ Ошибка подключения к Finam API")
        print("   Убедитесь, что установлена переменная окружения FINAM_ACCESS_TOKEN")
