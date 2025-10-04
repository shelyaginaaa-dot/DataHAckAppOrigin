"""
Finam Executor - модуль для выполнения торговых команд через Finam TradeAPI
Преобразует JSON команды от LLM в вызовы API и форматирует ответы
"""

import logging
from typing import Dict, Any, List, Optional
from finam_client import FinamAPIClient

logger = logging.getLogger(__name__)


class FinamExecutor:
    """
    Исполнитель торговых команд для Finam TradeAPI
    
    Принимает JSON команды от LLM и выполняет соответствующие операции:
    - Получение котировок
    - Управление портфелем
    - Создание/отмена ордеров
    - Множественные команды
    """
    
    def __init__(self, client: FinamAPIClient, account_id: str):
        """
        Инициализация исполнителя
        
        Args:
            client: Экземпляр FinamAPIClient
            account_id: ID счета для торговых операций
        """
        self.client = client
        self.account_id = account_id
        logger.info(f"✅ Finam Executor инициализирован для счета: {account_id}")
    
    # ========== ОСНОВНЫЕ КОМАНДЫ ==========
    
    def execute_quote(self, symbol: str) -> Dict[str, Any]:
        """
        Получить котировку инструмента
        
        Args:
            symbol: Символ инструмента (SBER@MISX)
        
        Returns:
            {
                "success": True,
                "symbol": "SBER@MISX",
                "price": 250.50,
                "bid": 250.45,
                "ask": 250.55,
                "change": 2.5,
                "change_percent": 1.01,
                "volume": 1000000,
                "message": "Цена Сбербанка: 250.50₽ (↑2.50, +1.01%)"
            }
        """
        logger.info(f"📊 Получение котировки: {symbol}")
        
        try:
            # Форматируем символ если нужно
            if "@" not in symbol:
                symbol = self.client.format_symbol(symbol, "MISX")
            
            # Получаем котировку
            quote_data = self.client.get_quote(symbol)
            
            # Проверяем ошибки
            if "error" in quote_data:
                return {
                    "success": False,
                    "symbol": symbol,
                    "error": quote_data.get("error", "Unknown error"),
                    "message": f"❌ Ошибка получения котировки {symbol}: {quote_data.get('error', 'Unknown error')}"
                }
            
            # Извлекаем данные
            last_price = quote_data.get("last", quote_data.get("price", 0))
            bid = quote_data.get("bid", 0)
            ask = quote_data.get("ask", 0)
            change = quote_data.get("change", 0)
            change_percent = quote_data.get("change_percent", 0)
            volume = quote_data.get("volume", 0)
            
            # Форматируем сообщение
            change_sign = "↑" if change >= 0 else "↓"
            ticker, _ = self.client.parse_symbol(symbol)
            
            message = (
                f"📊 **{ticker}**: {last_price:.2f}₽\n"
                f"   Изменение: {change_sign}{abs(change):.2f} ({change_percent:+.2f}%)\n"
                f"   Bid/Ask: {bid:.2f} / {ask:.2f}₽\n"
                f"   Объём: {volume:,}"
            )
            
            return {
                "success": True,
                "symbol": symbol,
                "price": last_price,
                "bid": bid,
                "ask": ask,
                "change": change,
                "change_percent": change_percent,
                "volume": volume,
                "message": message
            }
        
        except Exception as e:
            logger.error(f"❌ Ошибка получения котировки: {e}")
            return {
                "success": False,
                "symbol": symbol,
                "error": str(e),
                "message": f"❌ Ошибка получения котировки {symbol}: {str(e)}"
            }
    
    def execute_portfolio(self) -> Dict[str, Any]:
        """
        Получить информацию о портфеле
        
        Returns:
            {
                "success": True,
                "equity": 105250.50,
                "cash": 100000.00,
                "available_cash": 95000.00,
                "unrealized_pnl": 250.50,
                "positions": [
                    {
                        "symbol": "SBER@MISX",
                        "quantity": 10,
                        "avg_price": 250.00,
                        "current_price": 250.50,
                        "unrealized_pnl": 5.00,
                        "pnl_percent": 0.20
                    },
                    ...
                ],
                "message": "Портфель: Equity 105,250₽, Наличные 100,000₽..."
            }
        """
        logger.info(f"💼 Получение портфеля: {self.account_id}")
        
        try:
            # Получаем данные счета
            account_data = self.client.get_account(self.account_id)
            
            # Проверяем ошибки
            if "error" in account_data:
                return {
                    "success": False,
                    "error": account_data.get("error", "Unknown error"),
                    "message": f"❌ Ошибка получения портфеля: {account_data.get('error', 'Unknown error')}"
                }
            
            # Извлекаем данные
            equity = account_data.get("equity", 0)
            cash = account_data.get("cash", 0)
            available_cash = account_data.get("available_cash", cash)
            unrealized_pnl = account_data.get("unrealized_pnl", 0)
            positions = account_data.get("positions", [])
            
            # Форматируем позиции
            formatted_positions = []
            for pos in positions:
                symbol = pos.get("symbol", "")
                quantity = pos.get("quantity", 0)
                avg_price = pos.get("avg_price", 0)
                current_price = pos.get("current_price", 0)
                pos_pnl = pos.get("unrealized_pnl", 0)
                
                pnl_percent = (pos_pnl / (avg_price * quantity) * 100) if (avg_price * quantity) > 0 else 0
                
                formatted_positions.append({
                    "symbol": symbol,
                    "quantity": quantity,
                    "avg_price": avg_price,
                    "current_price": current_price,
                    "unrealized_pnl": pos_pnl,
                    "pnl_percent": pnl_percent
                })
            
            # Форматируем сообщение
            pnl_sign = "↑" if unrealized_pnl >= 0 else "↓"
            message_parts = [
                f"💼 **Портфель**",
                f"   Equity: {equity:,.2f}₽",
                f"   Наличные: {cash:,.2f}₽",
                f"   Доступно: {available_cash:,.2f}₽",
                f"   P&L: {pnl_sign}{abs(unrealized_pnl):,.2f}₽",
            ]
            
            if positions:
                message_parts.append(f"\n📊 **Позиции ({len(positions)}):**")
                for pos in formatted_positions:
                    ticker, _ = self.client.parse_symbol(pos["symbol"])
                    pos_sign = "↑" if pos["unrealized_pnl"] >= 0 else "↓"
                    message_parts.append(
                        f"   • {ticker}: {pos['quantity']} шт. @ {pos['avg_price']:.2f}₽ "
                        f"→ {pos['current_price']:.2f}₽ "
                        f"({pos_sign}{abs(pos['unrealized_pnl']):.2f}₽, {pos['pnl_percent']:+.2f}%)"
                    )
            else:
                message_parts.append("\n📊 Позиции: отсутствуют")
            
            message = "\n".join(message_parts)
            
            return {
                "success": True,
                "equity": equity,
                "cash": cash,
                "available_cash": available_cash,
                "unrealized_pnl": unrealized_pnl,
                "positions": formatted_positions,
                "message": message
            }
        
        except Exception as e:
            logger.error(f"❌ Ошибка получения портфеля: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": f"❌ Ошибка получения портфеля: {str(e)}"
            }
    
    def execute_buy(
        self, 
        symbol: str, 
        quantity: int, 
        price: Optional[float] = None,
        order_type: str = "market"
    ) -> Dict[str, Any]:
        """
        Создать ордер на покупку
        
        Args:
            symbol: Символ инструмента
            quantity: Количество
            price: Цена (для limit ордеров)
            order_type: Тип ордера (market или limit)
        
        Returns:
            {
                "success": True,
                "order_id": "ORD123456",
                "symbol": "SBER@MISX",
                "side": "buy",
                "quantity": 10,
                "price": 250.50,
                "status": "active",
                "message": "Ордер на покупку создан..."
            }
        """
        logger.info(f"🛒 Создание ордера на покупку: {quantity} {symbol} @ {price or 'market'}")
        
        try:
            # Форматируем символ
            if "@" not in symbol:
                symbol = self.client.format_symbol(symbol, "MISX")
            
            # Подготавливаем данные ордера
            order_data = {
                "symbol": symbol,
                "side": "buy",
                "quantity": quantity,
                "type": order_type,
            }
            
            if order_type == "limit" and price is not None:
                order_data["price"] = price
            
            # Создаём ордер
            result = self.client.create_order(self.account_id, order_data)
            
            # Проверяем ошибки
            if "error" in result:
                return {
                    "success": False,
                    "error": result.get("error", "Unknown error"),
                    "message": f"❌ Ошибка создания ордера: {result.get('error', 'Unknown error')}"
                }
            
            # Извлекаем данные
            order_id = result.get("order_id", "UNKNOWN")
            status = result.get("status", "unknown")
            filled_price = result.get("price", price or 0)
            
            ticker, _ = self.client.parse_symbol(symbol)
            
            # Форматируем сообщение
            if order_type == "market":
                message = (
                    f"✅ Рыночный ордер на покупку создан!\n"
                    f"   ID: {order_id}\n"
                    f"   {ticker}: {quantity} шт.\n"
                    f"   Статус: {status}"
                )
            else:
                message = (
                    f"✅ Лимитный ордер на покупку создан!\n"
                    f"   ID: {order_id}\n"
                    f"   {ticker}: {quantity} шт. @ {price:.2f}₽\n"
                    f"   Статус: {status}"
                )
            
            return {
                "success": True,
                "order_id": order_id,
                "symbol": symbol,
                "side": "buy",
                "quantity": quantity,
                "price": filled_price,
                "order_type": order_type,
                "status": status,
                "message": message
            }
        
        except Exception as e:
            logger.error(f"❌ Ошибка создания ордера на покупку: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": f"❌ Ошибка создания ордера на покупку: {str(e)}"
            }
    
    def execute_sell(
        self, 
        symbol: str, 
        quantity: int, 
        price: Optional[float] = None,
        order_type: str = "market"
    ) -> Dict[str, Any]:
        """
        Создать ордер на продажу
        
        Args:
            symbol: Символ инструмента
            quantity: Количество
            price: Цена (для limit ордеров)
            order_type: Тип ордера (market или limit)
        
        Returns:
            {
                "success": True,
                "order_id": "ORD123457",
                "symbol": "GAZP@MISX",
                "side": "sell",
                "quantity": 5,
                "price": 180.50,
                "status": "active",
                "message": "Ордер на продажу создан..."
            }
        """
        logger.info(f"📉 Создание ордера на продажу: {quantity} {symbol} @ {price or 'market'}")
        
        try:
            # Форматируем символ
            if "@" not in symbol:
                symbol = self.client.format_symbol(symbol, "MISX")
            
            # Подготавливаем данные ордера
            order_data = {
                "symbol": symbol,
                "side": "sell",
                "quantity": quantity,
                "type": order_type,
            }
            
            if order_type == "limit" and price is not None:
                order_data["price"] = price
            
            # Создаём ордер
            result = self.client.create_order(self.account_id, order_data)
            
            # Проверяем ошибки
            if "error" in result:
                return {
                    "success": False,
                    "error": result.get("error", "Unknown error"),
                    "message": f"❌ Ошибка создания ордера: {result.get('error', 'Unknown error')}"
                }
            
            # Извлекаем данные
            order_id = result.get("order_id", "UNKNOWN")
            status = result.get("status", "unknown")
            filled_price = result.get("price", price or 0)
            
            ticker, _ = self.client.parse_symbol(symbol)
            
            # Форматируем сообщение
            if order_type == "market":
                message = (
                    f"✅ Рыночный ордер на продажу создан!\n"
                    f"   ID: {order_id}\n"
                    f"   {ticker}: {quantity} шт.\n"
                    f"   Статус: {status}"
                )
            else:
                message = (
                    f"✅ Лимитный ордер на продажу создан!\n"
                    f"   ID: {order_id}\n"
                    f"   {ticker}: {quantity} шт. @ {price:.2f}₽\n"
                    f"   Статус: {status}"
                )
            
            return {
                "success": True,
                "order_id": order_id,
                "symbol": symbol,
                "side": "sell",
                "quantity": quantity,
                "price": filled_price,
                "order_type": order_type,
                "status": status,
                "message": message
            }
        
        except Exception as e:
            logger.error(f"❌ Ошибка создания ордера на продажу: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": f"❌ Ошибка создания ордера на продажу: {str(e)}"
            }
    
    def execute_orders(self) -> Dict[str, Any]:
        """
        Получить список активных ордеров
        
        Returns:
            {
                "success": True,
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
                ],
                "message": "Активные ордера (2)..."
            }
        """
        logger.info(f"📋 Получение списка ордеров: {self.account_id}")
        
        try:
            # Получаем ордера (без параметра status, согласно API документации)
            orders_data = self.client.get_orders(self.account_id)
            
            # Проверяем ошибки
            if "error" in orders_data:
                return {
                    "success": False,
                    "error": orders_data.get("error", "Unknown error"),
                    "message": f"❌ Ошибка получения ордеров: {orders_data.get('error', 'Unknown error')}"
                }
            
            # Извлекаем данные
            orders = orders_data.get("orders", [])
            
            # Форматируем сообщение
            if not orders:
                message = "📋 Активных ордеров нет"
            else:
                message_parts = [f"📋 **Активные ордера ({len(orders)}):**"]
                for order in orders:
                    order_id = order.get("order_id", "UNKNOWN")
                    symbol = order.get("symbol", "")
                    ticker, _ = self.client.parse_symbol(symbol)
                    side = order.get("side", "")
                    quantity = order.get("quantity", 0)
                    price = order.get("price", 0)
                    filled_qty = order.get("filled_qty", 0)
                    status = order.get("status", "")
                    
                    side_emoji = "🛒" if side == "buy" else "📉"
                    side_text = "Покупка" if side == "buy" else "Продажа"
                    
                    message_parts.append(
                        f"   {side_emoji} {order_id}: {side_text} {ticker}\n"
                        f"      {quantity} шт. @ {price:.2f}₽ (исполнено: {filled_qty})\n"
                        f"      Статус: {status}"
                    )
                
                message = "\n".join(message_parts)
            
            return {
                "success": True,
                "orders": orders,
                "message": message
            }
        
        except Exception as e:
            logger.error(f"❌ Ошибка получения ордеров: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": f"❌ Ошибка получения ордеров: {str(e)}"
            }
    
    def execute_cancel(self, order_id: str) -> Dict[str, Any]:
        """
        Отменить ордер
        
        Args:
            order_id: ID ордера
        
        Returns:
            {
                "success": True,
                "order_id": "ORD123456",
                "message": "Ордер отменён успешно"
            }
        """
        logger.info(f"❌ Отмена ордера: {order_id}")
        
        try:
            # Отменяем ордер
            result = self.client.cancel_order(self.account_id, order_id)
            
            # Проверяем ошибки
            if "error" in result:
                return {
                    "success": False,
                    "order_id": order_id,
                    "error": result.get("error", "Unknown error"),
                    "message": f"❌ Ошибка отмены ордера {order_id}: {result.get('error', 'Unknown error')}"
                }
            
            # Форматируем сообщение
            message = f"✅ Ордер {order_id} успешно отменён"
            
            return {
                "success": True,
                "order_id": order_id,
                "message": message
            }
        
        except Exception as e:
            logger.error(f"❌ Ошибка отмены ордера: {e}")
            return {
                "success": False,
                "order_id": order_id,
                "error": str(e),
                "message": f"❌ Ошибка отмены ордера {order_id}: {str(e)}"
            }
    
    def execute_multi(self, commands: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Выполнить последовательность команд
        
        Args:
            commands: Список команд
                [
                    {"action": "buy", "symbol": "SBER@MISX", "quantity": 10},
                    {"action": "sell", "symbol": "GAZP@MISX", "quantity": 5},
                    ...
                ]
        
        Returns:
            {
                "success": True,
                "results": [result1, result2, ...],
                "message": "Выполнено 2 команды..."
            }
        """
        logger.info(f"🔄 Выполнение последовательности команд: {len(commands)}")
        
        results = []
        success_count = 0
        error_count = 0
        
        for i, cmd in enumerate(commands, 1):
            action = cmd.get("action", "")
            logger.info(f"   Команда {i}/{len(commands)}: {action}")
            
            try:
                if action == "buy":
                    result = self.execute_buy(
                        cmd.get("symbol", ""),
                        cmd.get("quantity", 0),
                        cmd.get("price"),
                        cmd.get("order_type", "market")
                    )
                elif action == "sell":
                    result = self.execute_sell(
                        cmd.get("symbol", ""),
                        cmd.get("quantity", 0),
                        cmd.get("price"),
                        cmd.get("order_type", "market")
                    )
                elif action == "quote":
                    result = self.execute_quote(cmd.get("symbol", ""))
                elif action == "cancel":
                    result = self.execute_cancel(cmd.get("order_id", ""))
                else:
                    result = {
                        "success": False,
                        "error": f"Неизвестная команда: {action}",
                        "message": f"❌ Неизвестная команда: {action}"
                    }
                
                results.append(result)
                if result.get("success", False):
                    success_count += 1
                else:
                    error_count += 1
            
            except Exception as e:
                logger.error(f"❌ Ошибка выполнения команды {i}: {e}")
                results.append({
                    "success": False,
                    "error": str(e),
                    "message": f"❌ Ошибка команды {i}: {str(e)}"
                })
                error_count += 1
        
        # Форматируем сообщение
        message_parts = [
            f"🔄 **Выполнено команд: {len(commands)}**",
            f"   ✅ Успешно: {success_count}",
        ]
        
        if error_count > 0:
            message_parts.append(f"   ❌ Ошибок: {error_count}")
        
        message_parts.append("\n📊 **Результаты:**")
        for i, result in enumerate(results, 1):
            status_emoji = "✅" if result.get("success", False) else "❌"
            message_parts.append(f"{i}. {status_emoji} {result.get('message', 'Нет сообщения')}")
        
        message = "\n".join(message_parts)
        
        return {
            "success": error_count == 0,
            "results": results,
            "success_count": success_count,
            "error_count": error_count,
            "message": message
        }


# Пример использования
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    # Создаём клиент и исполнителя
    client = FinamAPIClient()
    executor = FinamExecutor(client, account_id="ACC-001-A")
    
    # Пример: получение котировки
    result = executor.execute_quote("SBER@MISX")
    print(result["message"])
