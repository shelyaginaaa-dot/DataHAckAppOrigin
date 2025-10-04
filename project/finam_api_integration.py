#!/usr/bin/env python3
"""
Исправленная интеграция Finam API с методами рыночных данных
"""

import sys
import os
import logging
import requests
from typing import Dict, Any, Optional, List
from pathlib import Path

# Добавляем путь к finam_api
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'finam_api'))

from get_account_data import FinamAccountData

logger = logging.getLogger(__name__)


class FinamAPIIntegration:
    """
    Интеграция с исправленным Finam API
    Включает методы для рыночных данных и котировок
    """
    
    def __init__(self, jwt_token: str, account_id: str):
        """
        Инициализация интеграции
        
        Args:
            jwt_token: JWT токен для API
            account_id: ID счета (например, TRQD05:385123)
        """
        self.jwt_token = jwt_token
        self.account_id = account_id
        self.api_client = FinamAccountData()
        logger.info(f"✅ Finam API Integration инициализирован для счета: {account_id}")
    
    # ========== СЧЕТ И ПОЗИЦИИ ==========
    
    def get_account_info(self) -> Dict[str, Any]:
        """
        Получить полную информацию о счете
        
        Returns:
            {
                "success": True,
                "account_data": {...},
                "positions": [...],
                "orders": [...],
                "message": "..."
            }
        """
        logger.info(f"📊 Получение информации о счете: {self.account_id}")
        
        try:
            # Получаем данные счета (включает позиции)
            account_data = self.api_client.get_account_data(self.jwt_token, self.account_id)
            
            if not account_data:
                return {
                    "success": False,
                    "error": "Не удалось получить данные счета",
                    "message": "❌ Ошибка получения данных счета"
                }
            
            # Получаем заявки
            orders = self.api_client.get_orders(self.jwt_token, self.account_id)
            if orders is None:
                orders = []
            
            # Извлекаем позиции из данных счета
            positions = account_data.get('positions', [])
            
            # Форматируем данные
            equity = account_data.get('equity', {}).get('value', '0')
            cash_list = account_data.get('cash', [])
            cash = cash_list[0].get('units', '0') if cash_list else '0'
            unrealized_pnl = account_data.get('unrealized_profit', {}).get('value', '0')
            
            # Форматируем сообщение
            message_parts = [
                f"💼 **Счет {self.account_id}**",
                f"   Equity: {float(equity):,.2f} ₽",
                f"   Наличные: {float(cash):,.2f} ₽",
                f"   Нереализованная P&L: {float(unrealized_pnl):,.2f} ₽",
                f"   Позиций: {len(positions)}",
                f"   Активных заявок: {len(orders)}"
            ]
            
            if positions:
                message_parts.append("\n📊 **Позиции:**")
                for pos in positions:
                    symbol = pos.get('symbol', 'N/A')
                    quantity = pos.get('quantity', {}).get('value', '0')
                    message_parts.append(f"   • {symbol}: {quantity} шт.")
            
            if orders:
                message_parts.append("\n📋 **Активные заявки:**")
                for order in orders[:5]:  # Показываем первые 5
                    order_id = order.get('order_id', 'N/A')
                    symbol = order.get('symbol', 'N/A')
                    side = order.get('side', 'N/A')
                    quantity = order.get('quantity', {}).get('value', '0')
                    message_parts.append(f"   • {order_id}: {side} {symbol} {quantity}")
            
            message = "\n".join(message_parts)
            
            return {
                "success": True,
                "account_data": account_data,
                "positions": positions,
                "orders": orders,
                "equity": float(equity),
                "cash": float(cash),
                "unrealized_pnl": float(unrealized_pnl),
                "message": message
            }
        
        except Exception as e:
            logger.error(f"❌ Ошибка получения информации о счете: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": f"❌ Ошибка получения информации о счете: {str(e)}"
            }
    
    def search_assets(self, query: str, limit: int = 20) -> Dict[str, Any]:
        """
        Поиск инструментов по запросу
        
        Args:
            query: Поисковый запрос (тикер или название)
            limit: Максимальное количество результатов
            
        Returns:
            {
                "success": True,
                "assets": [...],
                "message": "..."
            }
        """
        logger.info(f"🔍 Поиск инструментов: {query}")
        
        try:
            # Получаем список всех инструментов
            all_assets = self.api_client.get_assets(self.jwt_token)
            
            if not all_assets:
                return {
                    "success": False,
                    "error": "Не удалось получить список инструментов",
                    "message": "❌ Ошибка получения списка инструментов"
                }
            
            if not isinstance(all_assets, list) or len(all_assets) == 0:
                return {
                    "success": False,
                    "error": "Список инструментов пуст",
                    "message": "❌ Список инструментов пуст"
                }
            
            # Фильтруем по запросу
            query_lower = query.lower()
            filtered_assets = []
            
            for asset in all_assets:
                symbol = asset.get('symbol', '').lower()
                name = asset.get('name', '').lower()
                
                # Ищем совпадения в символе или названии
                if (query_lower in symbol or 
                    query_lower in name or
                    symbol.startswith(query_lower)):
                    filtered_assets.append(asset)
                    
                    if len(filtered_assets) >= limit:
                        break
            
            # Форматируем сообщение
            message_parts = [
                f"🔍 **Поиск: '{query}'**",
                f"   Найдено: {len(filtered_assets)}"
            ]
            
            if filtered_assets:
                message_parts.append("\n📊 **Результаты:**")
                for asset in filtered_assets[:10]:  # Показываем первые 10
                    symbol = asset.get('symbol', 'N/A')
                    name = asset.get('name', 'N/A')
                    asset_type = asset.get('type', 'N/A')
                    message_parts.append(f"   • {symbol}: {name} ({asset_type})")
                
                if len(filtered_assets) > 10:
                    message_parts.append(f"   ... и еще {len(filtered_assets) - 10}")
            else:
                message_parts.append("\n❌ Инструменты не найдены")
            
            message = "\n".join(message_parts)
            
            return {
                "success": True,
                "assets": filtered_assets,
                "query": query,
                "count": len(filtered_assets),
                "message": message
            }
        
        except Exception as e:
            logger.error(f"❌ Ошибка поиска инструментов: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": f"❌ Ошибка поиска инструментов: {str(e)}"
            }
    
    # ========== РЫНОЧНЫЕ ДАННЫЕ ==========
    
    def get_bars(self, symbol: str, timeframe: str = "TIME_FRAME_D", days_back: int = 10) -> Dict[str, Any]:
        """
        Получить исторические свечи (бары) для инструмента
        
        Args:
            symbol: Символ инструмента (например, SBER@MISX)
            timeframe: Таймфрейм (TIME_FRAME_D, TIME_FRAME_H1, TIME_FRAME_W)
            days_back: Количество дней назад (по умолчанию 10)
            
        Returns:
            {
                "success": True,
                "bars": [{"open": {"value": "250.0"}, "close": {"value": "252.0"}, ...}],
                "message": "..."
            }
        """
        logger.info(f"📊 Получение свечей {symbol} ({timeframe}, {days_back} дней назад)")
        
        try:
            import requests
            from datetime import datetime, timedelta
            
            headers = {
                'Authorization': self.jwt_token,
                'Accept': 'application/json'
            }
            
            # Вычисляем временной интервал
            end_time = datetime.now()
            start_time = end_time - timedelta(days=days_back)
            
            # Форматируем в ISO формат
            start_iso = start_time.strftime("%Y-%m-%dT%H:%M:%S.000Z")
            end_iso = end_time.strftime("%Y-%m-%dT%H:%M:%S.000Z")
            
            url = f"https://api.finam.ru/v1/instruments/{symbol}/bars"
            params = {
                'timeframe': timeframe,
                'interval.start_time': start_iso,
                'interval.end_time': end_iso
            }
            
            response = requests.get(url, headers=headers, params=params)
            
            if response.status_code == 200:
                bars_data = response.json()
                
                # Обрабатываем ответ
                bars = bars_data.get('bars', [])
                
                if bars:
                    # Получаем последнюю свечу для цены
                    last_bar = bars[0] if bars else {}
                    close_price = last_bar.get("close", {}).get("value", "N/A")
                    
                    message = f"📊 **Свечи {symbol}** ({timeframe})\n"
                    message += f"   Получено: {len(bars)} свечей\n"
                    message += f"   Последняя цена: {close_price}₽"
                    
                    return {
                        "success": True,
                        "bars": bars,
                        "symbol": symbol,
                        "timeframe": timeframe,
                        "last_price": close_price,
                        "message": message
                    }
                else:
                    return {
                        "success": False,
                        "error": "Свечи не найдены",
                        "message": f"❌ Свечи для {symbol} не найдены"
                    }
            else:
                return {
                    "success": False,
                    "error": f"HTTP {response.status_code}: {response.text}",
                    "message": f"❌ Ошибка получения свечей: HTTP {response.status_code}"
                }
                
        except Exception as e:
            logger.error(f"❌ Ошибка получения свечей: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": f"❌ Ошибка получения свечей {symbol}: {str(e)}"
            }
    
    def get_last_quote(self, symbol: str) -> Dict[str, Any]:
        """
        Получить последнюю котировку инструмента
        Если прямые котировки недоступны, использует свечи
        
        Args:
            symbol: Символ инструмента (например, SBER@MISX)
            
        Returns:
            {
                "success": True,
                "quote": {"last": {"value": "250.0"}, "bid": {"value": "249.5"}, ...},
                "message": "..."
            }
        """
        logger.info(f"📊 Получение котировки: {symbol}")
        
        try:
            import requests
            
            headers = {
                'Authorization': self.jwt_token,
                'Accept': 'application/json'
            }
            
            url = f"https://api.finam.ru/v1/instruments/{symbol}/quotes/latest"
            
            response = requests.get(url, headers=headers)
            
            if response.status_code == 200:
                quote_data = response.json()
                
                # Извлекаем данные
                quote = quote_data.get('quote', {})
                last_price = quote.get('last', {}).get('value', 'N/A')
                bid_price = quote.get('bid', {}).get('value', 'N/A')
                ask_price = quote.get('ask', {}).get('value', 'N/A')
                
                message = f"📊 **{symbol}**\n"
                message += f"   Цена: {last_price}₽\n"
                message += f"   Bid/Ask: {bid_price} / {ask_price}₽"
                
                return {
                    "success": True,
                    "quote": quote,
                    "symbol": symbol,
                    "last_price": last_price,
                    "bid_price": bid_price,
                    "ask_price": ask_price,
                    "message": message
                }
            else:
                # Если прямые котировки не работают, пробуем через свечи
                logger.warning(f"⚠️  Прямые котировки недоступны для {symbol}, используем свечи")
                bars_result = self.get_bars(symbol, "TIME_FRAME_D", 1)
                
                if bars_result.get("success", False):
                    last_price = bars_result.get("last_price", "N/A")
                    return {
                        "success": True,
                        "quote": {"last": {"value": last_price}},
                        "symbol": symbol,
                        "last_price": last_price,
                        "message": f"📊 **{symbol}**: {last_price}₽ (из дневной свечи)"
                    }
                else:
                    return {
                        "success": False,
                        "error": f"HTTP {response.status_code}: {response.text}",
                        "message": f"❌ Котировка {symbol} недоступна: HTTP {response.status_code}"
                    }
                
        except Exception as e:
            logger.error(f"❌ Ошибка получения котировки: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": f"❌ Ошибка получения котировки {symbol}: {str(e)}"
            }

    def get_orderbook(self, symbol: str, depth: int = 10) -> Dict[str, Any]:
        """
        Получить стакан заявок для инструмента
        
        Args:
            symbol: Символ инструмента (например, "SBER@MISX")
            depth: Глубина стакана (по умолчанию 10)
            
        Returns:
            Dict с результатом запроса
        """
        try:
            logger.info(f"📊 Получение стакана для {symbol}")
            
            # Используем requests напрямую с правильной авторизацией
            url = f"https://api.finam.ru/v1/instruments/{symbol}/orderbook"
            
            headers = {
                'Authorization': self.jwt_token,  # БЕЗ "Bearer"!
                'Accept': 'application/json',
                'Content-Type': 'application/json'
            }
            
            # Не передаем параметр depth - API его не поддерживает
            response = requests.get(url, headers=headers, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                orderbook = data.get('orderbook', {})
                
                bids = orderbook.get('bids', [])
                asks = orderbook.get('asks', [])
                
                # Форматируем сообщение
                message_lines = [f"📊 **Стакан {symbol}**"]
                
                if bids or asks:
                    message_lines.append("")
                    message_lines.append("**Продажа (Ask):**")
                    
                    # Показываем asks в обратном порядке (от худших к лучшим)
                    for ask in reversed(asks[:5]):
                        price = ask.get('price', 0)
                        quantity = ask.get('quantity', 0)
                        message_lines.append(f"  {price}₽ × {quantity}")
                    
                    message_lines.append("")
                    message_lines.append("**Покупка (Bid):**")
                    
                    # Показываем bids от лучших к худшим
                    for bid in bids[:5]:
                        price = bid.get('price', 0)
                        quantity = bid.get('quantity', 0)
                        message_lines.append(f"  {price}₽ × {quantity}")
                    
                    # Спред
                    if bids and asks:
                        best_bid = bids[0].get('price', 0)
                        best_ask = asks[0].get('price', 0)
                        spread = best_ask - best_bid
                        spread_pct = (spread / best_ask * 100) if best_ask > 0 else 0
                        message_lines.append("")
                        message_lines.append(f"**Спред:** {spread:.2f}₽ ({spread_pct:.2f}%)")
                else:
                    message_lines.append("Стакан пуст (торги закрыты или низкая ликвидность)")
                
                return {
                    "success": True,
                    "data": orderbook,
                    "bids": bids,
                    "asks": asks,
                    "message": "\n".join(message_lines)
                }
            
            elif response.status_code == 401:
                return {
                    "success": False,
                    "error": "Ошибка авторизации",
                    "message": f"❌ Ошибка авторизации для стакана {symbol}"
                }
            
            elif response.status_code == 404:
                return {
                    "success": False,
                    "error": "Инструмент не найден",
                    "message": f"❌ Инструмент {symbol} не найден"
                }
            
            else:
                error_text = response.text
                return {
                    "success": False,
                    "error": f"HTTP {response.status_code}: {error_text}",
                    "message": f"❌ Ошибка получения стакана {symbol}: HTTP {response.status_code}"
                }
                
        except Exception as e:
            logger.error(f"❌ Ошибка получения стакана {symbol}: {e}")
            return {
                "success": False,
                "error": f"Ошибка получения стакана: {e}",
                "message": f"❌ Ошибка получения стакана {symbol}: {e}"
            }


def create_integration_from_config() -> Optional[FinamAPIIntegration]:
    """
    Создать интеграцию из конфигурации проекта
    
    Returns:
        Экземпляр FinamAPIIntegration или None при ошибке
    """
    try:
        # Читаем JWT токен из jwt_token.txt
        jwt_token_file = Path(__file__).parent / 'jwt_token.txt'
        
        if not jwt_token_file.exists():
            logger.error("❌ Файл jwt_token.txt не найден")
            return None
        
        with open(jwt_token_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Извлекаем JWT токен
        import re
        token_match = re.search(r'"token":\s*"([^"]+)"', content)
        if not token_match:
            logger.error("❌ JWT токен не найден в jwt_token.txt")
            return None
        
        jwt_token = token_match.group(1)
        
        # Извлекаем account_id и scope
        account_num = None
        scope = None
        
        lines = content.split('\n')
        for line in lines:
            if line.strip().startswith('num:'):
                account_num = line.split(':', 1)[1].strip()
            elif line.strip().startswith('Scope:'):
                scope = line.split(':', 1)[1].strip()
        
        if not account_num or not scope:
            logger.error("❌ Account ID или Scope не найден в jwt_token.txt")
            return None
        
        account_id = f"{scope}:{account_num}"
        
        return FinamAPIIntegration(jwt_token, account_id)
    
    except Exception as e:
        logger.error(f"❌ Ошибка создания интеграции: {e}")
        return None


# Пример использования
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    integration = create_integration_from_config()
    if integration:
        # Тест получения информации о счете
        result = integration.get_account_info()
        print(result["message"])
        
        # Тест поиска инструментов
        search_result = integration.search_assets("SBER")
        print(search_result["message"])
        
        # Тест получения котировки
        quote_result = integration.get_last_quote("SBER@MISX")
        print(quote_result["message"])
        
        # Тест получения стакана
        orderbook_result = integration.get_orderbook("SBER@MISX")
        print(orderbook_result["message"])