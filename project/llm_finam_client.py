"""
LLM Finam Client - специализированный клиент для работы с Finam TradeAPI через LLM
Заменяет старый MCP-based подход на полноценную интеграцию с Finam API
"""

import json
import logging
import sys
from typing import Dict, Any, Optional
from pathlib import Path

# Finam imports
from finam_client import FinamAPIClient
from finam_executor import FinamExecutor
from finam_api_integration import FinamAPIIntegration, create_integration_from_config
from token_manager import start_token_auto_update, stop_token_auto_update
import config

# Импорты для LLM (аналогично llm_client.py)
import requests
import uuid
import base64
import urllib3
from datetime import datetime

# Отключаем предупреждения SSL для GigaChat
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

logger = logging.getLogger(__name__)


class LLMFinamClient:
    """
    Клиент для работы с LLM и Finam TradeAPI
    
    Преобразует естественный язык в команды Finam API используя LLM
    """
    
    def __init__(self, llm_provider: str = None, account_id: str = None):
        """
        Инициализация клиента
        
        Args:
            llm_provider: Провайдер LLM (openai, gigachat, huggingface)
            account_id: ID счета Finam (по умолчанию из config)
        """
        self.llm_provider = llm_provider or config.DEFAULT_LLM
        self.llm_config = config.LLM_CONFIGS.get(self.llm_provider, {})
        
        # Finam Configuration
        self.finam_config = config.FINAM_CONFIG
        self.account_id = account_id or self.finam_config.get("account_id", "")
        
        # Инициализация Finam клиента
        self.finam_integration = None
        
        try:
            # Создаём интеграцию с исправленным API
            self.finam_integration = create_integration_from_config()
            
            if self.finam_integration:
                logger.info(f"✅ Finam API Integration готов для счета: {self.finam_integration.account_id}")
            else:
                logger.warning("⚠️  Finam API Integration не удалось создать")
            
            # Создаём старый клиент для совместимости
            self.finam_client = FinamAPIClient(
                access_token=self.finam_config.get("api_token"),
                base_url=self.finam_config.get("api_base_url")
            )
            self.finam_executor = FinamExecutor(self.finam_client, self.account_id)
            logger.info(f"✅ Finam Client инициализирован (account: {self.account_id})")
        except Exception as e:
            logger.warning(f"⚠️  Ошибка инициализации Finam Client: {e}")
            self.finam_client = None
            self.finam_executor = None
            self.finam_integration = None
        
        # LLM токен для GigaChat
        self.access_token = None
        self.token_expires_at = None
        
        # Загружаем промпт
        self.trading_prompt = self._load_trading_prompt()
        
        # Запускаем автообновление токена
        logger.info("🔄 Запуск автообновления JWT токена...")
        start_token_auto_update()
        
        logger.info(f"🤖 LLM Finam Client инициализирован: {self.llm_provider}")
    
    def _load_trading_prompt(self) -> str:
        """Загрузить промпт для торговли из файла"""
        prompt_file = Path(__file__).parent / "finam_trading_prompt.txt"
        
        if not prompt_file.exists():
            logger.warning(f"⚠️  Файл промпта не найден: {prompt_file}")
            return "Ты - торговый ассистент для Finam TradeAPI."
        
        try:
            with open(prompt_file, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            logger.error(f"❌ Ошибка загрузки промпта: {e}")
            return "Ты - торговый ассистент для Finam TradeAPI."
    
    # ========== LLM МЕТОДЫ (скопированы из llm_client.py) ==========
    
    def _get_gigachat_token(self) -> str:
        """Получение токена доступа для GigaChat"""
        logger.debug("🔑 Проверка токена доступа...")
        
        if self.access_token and self.token_expires_at and datetime.now().timestamp() < self.token_expires_at:
            logger.debug(f"✅ Используем существующий токен (истекает: {datetime.fromtimestamp(self.token_expires_at)})")
            return self.access_token
        
        logger.info("🔄 Получение нового токена доступа...")
        
        try:
            rquid = str(uuid.uuid4())
            auth_string = f"{self.llm_config['client_id']}:{self.llm_config['client_secret']}"
            auth_b64 = base64.b64encode(auth_string.encode()).decode()
            
            headers = {
                'Content-Type': 'application/x-www-form-urlencoded',
                'Accept': 'application/json',
                'RqUID': rquid,
                'Authorization': f'Basic {auth_b64}'
            }
            
            data = {'scope': self.llm_config['scope']}
            
            response = requests.post(
                self.llm_config['auth_url'],
                headers=headers,
                data=data,
                timeout=60,
                verify=False
            )
            
            response.raise_for_status()
            token_data = response.json()
            
            self.access_token = token_data['access_token']
            self.token_expires_at = token_data['expires_at'] / 1000
            
            logger.info(f"✅ GigaChat токен получен")
            return self.access_token
        
        except Exception as e:
            logger.error(f"❌ Ошибка получения токена: {e}")
            raise
    
    def _call_gigachat(self, messages: list) -> str:
        """Вызов GigaChat API"""
        try:
            token = self._get_gigachat_token()
            
            headers = {
                'Content-Type': 'application/json',
                'Accept': 'application/json',
                'Authorization': f'Bearer {token}'
            }
            
            payload = {
                "model": self.llm_config["model"],
                "messages": messages,
                "temperature": self.llm_config["temperature"],
                "top_p": self.llm_config["top_p"],
                "n": 1,
                "stream": self.llm_config["stream"],
                "max_tokens": self.llm_config["max_tokens"],
                "repetition_penalty": self.llm_config["repetition_penalty"]
            }
            
            response = requests.post(
                f"{self.llm_config['base_url']}/chat/completions",
                headers=headers,
                json=payload,
                timeout=self.llm_config["timeout"],
                verify=False
            )
            
            response.raise_for_status()
            result = response.json()
            
            if 'choices' in result and len(result['choices']) > 0:
                return result['choices'][0]['message']['content'].strip()
            else:
                logger.error(f"❌ Неожиданный формат ответа: {result}")
                return "Ошибка: неожиданный формат ответа от GigaChat"
        
        except Exception as e:
            logger.error(f"❌ Ошибка вызова GigaChat: {e}")
            return f"Ошибка GigaChat: {e}"
    
    def _call_openai(self, messages: list) -> str:
        """Вызов OpenAI API"""
        import openai
        
        openai.api_key = self.llm_config["api_key"]
        
        response = openai.ChatCompletion.create(
            model=self.llm_config["model"],
            messages=messages,
            temperature=self.llm_config["temperature"],
            max_tokens=self.llm_config["max_tokens"]
        )
        
        return response.choices[0].message.content.strip()
    
    def _call_llm(self, messages: list) -> str:
        """Универсальный вызов LLM"""
        try:
            if self.llm_provider == "openai":
                return self._call_openai(messages)
            elif self.llm_provider == "gigachat":
                return self._call_gigachat(messages)
            else:
                raise ValueError(f"Неподдерживаемый LLM провайдер: {self.llm_provider}")
        except Exception as e:
            logger.error(f"❌ Ошибка вызова LLM: {e}")
            return f"Ошибка AI-модели: {e}"
    
    # ========== ОБРАБОТКА СООБЩЕНИЙ ==========
    
    def process_message(self, user_message: str) -> str:
        """
        Обработка сообщения пользователя
        
        Args:
            user_message: Сообщение от пользователя
        
        Returns:
            Ответ для пользователя
        """
        logger.info(f"📨 Получено сообщение: {user_message}")
        
        try:
            # Формируем сообщения для LLM
            messages = [
                {"role": "system", "content": self.trading_prompt},
                {"role": "user", "content": user_message}
            ]
            
            # Получаем ответ от LLM
            logger.info("🤖 Отправляем в LLM для анализа...")
            llm_response = self._call_llm(messages)
            logger.debug(f"📥 Ответ LLM: {llm_response}")
            
            # Парсим JSON из ответа
            command = self._parse_llm_response(llm_response)
            
            if not command:
                return "❌ Не удалось распознать команду. Попробуйте переформулировать."
            
            # Проверяем уверенность
            confidence = command.get("confidence", "low")
            
            if confidence == "low":
                # Низкая уверенность - возвращаем сообщение как чат
                return command.get("message", "Уточните ваш запрос")
            
            # Выполняем команду
            return self._execute_command(command)
        
        except Exception as e:
            logger.error(f"❌ Ошибка обработки сообщения: {e}")
            return f"❌ Ошибка: {str(e)}"
    
    def _parse_llm_response(self, response: str) -> Optional[Dict[str, Any]]:
        """Парсинг JSON ответа от LLM"""
        try:
            # Убираем markdown форматирование
            if response.startswith("```json"):
                response = response[7:]
            if response.startswith("```"):
                response = response[3:]
            if response.endswith("```"):
                response = response[:-3]
            
            response = response.strip()
            
            # Ищем JSON в ответе
            json_start = response.find('{')
            json_end = response.rfind('}')
            
            if json_start == -1 or json_end == -1:
                logger.warning("❌ JSON не найден в ответе LLM")
                return None
            
            json_str = response[json_start:json_end+1]
            command = json.loads(json_str)
            
            logger.info(f"✅ Распознана команда: {command.get('action', 'unknown')}")
            return command
        
        except json.JSONDecodeError as e:
            logger.error(f"❌ Ошибка парсинга JSON: {e}")
            logger.error(f"   Ответ: {response}")
            return None
        except Exception as e:
            logger.error(f"❌ Ошибка парсинга ответа: {e}")
            return None
    
    def _execute_command(self, command: Dict[str, Any]) -> str:
        """Выполнение команды"""
        action = command.get("action", "")
        
        # Проверяем наличие Finam executor
        if not self.finam_executor:
            return "❌ Finam API недоступен. Проверьте настройки и токен."
        
        try:
            if action == "quote":
                return self._execute_quote(command)
            elif action == "portfolio":
                return self._execute_portfolio()
            elif action == "buy":
                return self._execute_buy(command)
            elif action == "sell":
                return self._execute_sell(command)
            elif action == "orders":
                return self._execute_orders()
            elif action == "cancel":
                return self._execute_cancel(command)
            elif action == "multi":
                return self._execute_multi(command)
            elif action == "bars":
                return self._execute_bars(command)
            elif action == "orderbook":
                return self._execute_orderbook(command)
            elif action == "trades":
                return self._execute_trades(command)
            elif action == "analyze":
                return self._execute_analysis(command)
            elif action == "chat":
                return command.get("message", "Чем могу помочь?")
            else:
                return f"❌ Неизвестная команда: {action}"
        
        except Exception as e:
            logger.error(f"❌ Ошибка выполнения команды {action}: {e}")
            return f"❌ Ошибка выполнения команды: {str(e)}"
    
    def _execute_quote(self, command: Dict[str, Any]) -> str:
        """Получить котировку"""
        symbol = command.get("symbol", "")
        
        # Используем новый метод get_last_quote из интеграции
        if self.finam_integration:
            try:
                result = self.finam_integration.get_last_quote(symbol)
                
                if result.get("success", False):
                    # Котировка получена успешно
                    return result.get("message", f"📊 {symbol}: цена получена")
                else:
                    # Ошибка получения котировки, пробуем поиск инструмента
                    ticker = symbol.split('@')[0] if '@' in symbol else symbol
                    search_result = self.finam_integration.search_assets(ticker, limit=5)
                    
                    if search_result.get("success", False):
                        assets = search_result.get("assets", [])
                        if assets:
                            # Находим точное совпадение
                            exact_match = None
                            for asset in assets:
                                if asset.get("symbol", "") == symbol:
                                    exact_match = asset
                                    break
                            
                            if exact_match:
                                name = exact_match.get("name", "N/A")
                                asset_type = exact_match.get("type", "N/A")
                                return f"📊 **{symbol}**: {name} ({asset_type})\n⚠️  Котировки временно недоступны для этого инструмента."
                            else:
                                return f"📊 **{symbol}**: Найдено {len(assets)} похожих инструментов\n⚠️  Используйте поиск инструментов для уточнения."
                        else:
                            return f"❌ Инструмент {symbol} не найден в списке доступных"
                    else:
                        return f"❌ Инструмент {symbol} не найден: {result.get('error', 'Unknown error')}"
            
            except Exception as e:
                return f"❌ Ошибка получения котировки {symbol}: {str(e)}"
        
        # Fallback на старый метод
        if self.finam_executor:
            result = self.finam_executor.execute_quote(symbol)
            return result.get("message", "❌ Ошибка получения котировки")
        
        return "❌ Finam API недоступен"
    
    def _execute_orderbook(self, command: Dict[str, Any]) -> str:
        """Получить стакан заявок"""
        symbol = command.get("symbol", "")
        depth = command.get("depth", 10)
        
        if not symbol:
            return "❌ Укажите символ для получения стакана"
        
        # Используем новый метод get_orderbook из интеграции
        if self.finam_integration:
            try:
                result = self.finam_integration.get_orderbook(symbol, depth)
                
                if result.get("success", False):
                    # Стакан получен успешно
                    return result.get("message", f"📊 Стакан {symbol} получен")
                else:
                    # Ошибка получения стакана, пробуем поиск инструмента
                    ticker = symbol.split('@')[0] if '@' in symbol else symbol
                    search_result = self.finam_integration.search_assets(ticker, limit=5)
                    
                    if search_result.get("success", False):
                        assets = search_result.get("assets", [])
                        if assets:
                            # Находим точное совпадение
                            exact_match = None
                            for asset in assets:
                                if asset.get("symbol", "") == symbol:
                                    exact_match = asset
                                    break
                            
                            if exact_match:
                                name = exact_match.get("name", "N/A")
                                asset_type = exact_match.get("type", "N/A")
                                return f"📊 **{symbol}**: {name} ({asset_type})\n⚠️  Стакан временно недоступен для этого инструмента."
                            else:
                                return f"📊 **{symbol}**: Найдено {len(assets)} похожих инструментов\n⚠️  Используйте поиск инструментов для уточнения."
                        else:
                            return f"❌ Инструмент {symbol} не найден в списке доступных"
                    else:
                        return f"❌ Инструмент {symbol} не найден: {result.get('error', 'Unknown error')}"
            
            except Exception as e:
                return f"❌ Ошибка получения стакана {symbol}: {str(e)}"
        
        return "❌ Finam API недоступен"
    
    def _execute_analysis(self, command: Dict[str, Any]) -> str:
        """Выполнить технический анализ свечей"""
        symbol = command.get("symbol", "")
        period = command.get("period", "7")  # Количество дней
        timeframe = command.get("timeframe", "D")  # Таймфрейм
        
        if not symbol:
            return "❌ Укажите символ для анализа"
        
        # Преобразуем период в количество дней
        try:
            days_back = int(period)
        except (ValueError, TypeError):
            # Если период не число, пытаемся распарсить
            import re
            number_match = re.search(r'(\d+)', str(period))
            if number_match:
                days_back = int(number_match.group(1))
            else:
                days_back = 7  # По умолчанию неделя
        
        # Преобразуем таймфрейм в формат Finam API
        timeframe_mapping = {
            "M1": "TIME_FRAME_M1",
            "M5": "TIME_FRAME_M5", 
            "M15": "TIME_FRAME_M15",
            "M30": "TIME_FRAME_M30",
            "H1": "TIME_FRAME_H1",
            "H4": "TIME_FRAME_H4",
            "D": "TIME_FRAME_D",
            "W": "TIME_FRAME_W"
        }
        
        finam_timeframe = timeframe_mapping.get(timeframe, "TIME_FRAME_D")
        
        # Получаем свечи через интеграцию
        if not self.finam_integration:
            return "❌ Finam API недоступен"
        
        try:
            logger.info(f"📊 Получение данных для анализа {symbol}: {days_back} дней в таймфрейме {timeframe}")
            
            # Получаем свечи с указанным таймфреймом
            bars_result = self.finam_integration.get_bars(symbol, finam_timeframe, days_back)
            
            if not bars_result.get("success", False):
                return f"❌ Не удалось получить данные для {symbol}: {bars_result.get('error', 'Unknown error')}"
            
            bars = bars_result.get("bars", [])
            
            if not bars:
                return f"❌ Нет данных по {symbol} за указанный период"
            
            # Обрабатываем данные свечей
            candles_data = []
            prices = []
            
            for bar in bars:
                try:
                    open_val = float(bar.get('open', {}).get('value', 0))
                    high_val = float(bar.get('high', {}).get('value', 0))
                    low_val = float(bar.get('low', {}).get('value', 0))
                    close_val = float(bar.get('close', {}).get('value', 0))
                    volume_val = float(bar.get('volume', {}).get('value', 0))
                    time_val = bar.get('time', 'N/A')
                    
                    if close_val > 0:  # Валидная свеча
                        candles_data.append({
                            'time': time_val,
                            'open': open_val,
                            'high': high_val,
                            'low': low_val,
                            'close': close_val,
                            'volume': volume_val
                        })
                        prices.append(close_val)
                        
                except (ValueError, TypeError):
                    continue  # Пропускаем невалидные данные
            
            if not candles_data:
                return f"❌ Не удалось обработать данные по {symbol}"
            
            # Базовая статистика
            first_price = prices[0]
            last_price = prices[-1]
            min_price = min(prices)
            max_price = max(prices)
            price_change = last_price - first_price
            price_change_pct = (price_change / first_price * 100) if first_price > 0 else 0
            
            # Формируем промпт для LLM аналитика
            analysis_prompt = f"""Проведи технический анализ акции {symbol} за период {days_back} дней (получено {len(candles_data)} свечей в таймфрейме {timeframe}).

ЦЕНОВАЯ ДИНАМИКА:
- Начальная цена: {first_price:.2f}₽
- Текущая цена: {last_price:.2f}₽
- Изменение: {price_change:+.2f}₽ ({price_change_pct:+.2f}%)
- Диапазон: {min_price:.2f}₽ - {max_price:.2f}₽

ДЕТАЛЬНЫЕ ДАННЫЕ ПО СВЕЧАМ:"""

            # Добавляем последние 5-7 свечей для анализа
            recent_candles = candles_data[-min(7, len(candles_data)):]
            for i, candle in enumerate(recent_candles, 1):
                analysis_prompt += f"""
День {i}: {candle['time']}
  📈 Открытие: {candle['open']:.2f}₽, Максимум: {candle['high']:.2f}₽
  📉 Минимум: {candle['low']:.2f}₽, Закрытие: {candle['close']:.2f}₽
  📊 Объем: {candle['volume']:,.0f}"""

            analysis_prompt += f"""

ЗАДАЧИ ДЛЯ АНАЛИЗА:
1. Определи тренд (восходящий/нисходящий/боковой)
2. Найди уровни поддержки и сопротивления
3. Оцени объемы торгов и их динамику
4. Выяви паттерны или сигналы разворота
5. Дай торговые рекомендации (покупать/продавать/держать)
6. Укажи ключевые риски и возможности

ВАЖНО: Анализируй данные за запрошенный период {days_back} дней. Если получено {len(candles_data)} свечей, это нормально - API может возвращать больше данных из-за выходных или праздников.

Дай подробный технический анализ с конкретными рекомендациями и целевыми уровнями цен."""

            # Вызываем LLM для анализа
            logger.info("🤖 Отправляем данные в LLM для технического анализа...")
            
            analysis_messages = [
                {
                    "role": "system", 
                    "content": "Ты - опытный технический аналитик финансовых рынков. Анализируй данные и давай конкретные торговые рекомендации на основе технического анализа."
                },
                {
                    "role": "user",
                    "content": analysis_prompt
                }
            ]
            
            # Второй вызов LLM для анализа
            analysis_response = self._call_llm(analysis_messages)
            
            # Форматируем ответ
            result = f"📊 **Технический анализ {symbol}**\n"
            result += f"📅 Запрошенный период: {days_back} дней\n"
            result += f"📈 Таймфрейм: {timeframe}\n"
            result += f"📊 Получено свечей: {len(candles_data)}\n"
            result += f"💰 Изменение цены: {price_change:+.2f}₽ ({price_change_pct:+.2f}%)\n\n"
            result += "🤖 **Анализ от ИИ:**\n"
            result += analysis_response
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Ошибка анализа {symbol}: {e}")
            return f"❌ Ошибка выполнения анализа {symbol}: {str(e)}"
    
    def _execute_portfolio(self) -> str:
        """Получить портфель"""
        # Используем новую интеграцию если доступна
        if self.finam_integration:
            result = self.finam_integration.get_account_info()
            return result.get("message", "❌ Ошибка получения портфеля")
        
        # Fallback на старый метод
        if self.finam_executor:
            result = self.finam_executor.execute_portfolio()
            return result.get("message", "❌ Ошибка получения портфеля")
        
        return "❌ Finam API недоступен"
    
    def _execute_buy(self, command: Dict[str, Any]) -> str:
        """Создать ордер на покупку"""
        symbol = command.get("symbol", "")
        quantity = command.get("quantity", 0)
        price = command.get("price")
        order_type = command.get("order_type", "market")
        
        if not symbol or quantity <= 0:
            return "❌ Укажите символ и количество для покупки"
        
        # Проверяем доступность инструмента через новую интеграцию
        if self.finam_integration:
            ticker = symbol.split('@')[0] if '@' in symbol else symbol
            search_result = self.finam_integration.search_assets(ticker, limit=5)
            
            if search_result.get("success", False):
                assets = search_result.get("assets", [])
                exact_match = any(asset.get("symbol", "") == symbol for asset in assets)
                
                if not exact_match:
                    return f"❌ Инструмент {symbol} не найден в списке доступных для торговли"
                
                # Получаем текущую цену для информации
                quote_result = self.finam_integration.get_last_quote(symbol)
                current_price = "неизвестна"
                if quote_result.get("success", False):
                    current_price = quote_result.get("last_price", "неизвестна")
                
                if order_type == "market":
                    return f"💰 **Рыночный ордер на покупку {quantity} {symbol}**\n" \
                           f"Текущая цена: {current_price}₽\n" \
                           f"Примерная стоимость: {float(current_price) * quantity if current_price != 'неизвестна' else 'неизвестна'}₽\n" \
                           f"⚠️  Для реального исполнения обратитесь к администратору.\n" \
                           f"📊 Ордер будет исполнен по рыночной цене."
                else:
                    return f"💡 Лимитный ордер на покупку {quantity} {symbol} по цене {price}₽\n" \
                           f"⚠️  Котировки недоступны для проверки цены.\n" \
                           f"Для подтверждения торговли обратитесь к администратору."
        
        # Fallback на старый метод
        if not self.finam_executor:
            return "❌ Finam API недоступен"
        
        result = self.finam_executor.execute_buy(symbol, quantity, price, order_type)
        return result.get("message", "❌ Ошибка создания ордера")
    
    def _execute_sell(self, command: Dict[str, Any]) -> str:
        """Создать ордер на продажу"""
        symbol = command.get("symbol", "")
        quantity = command.get("quantity", 0)
        price = command.get("price")
        order_type = command.get("order_type", "market")
        
        if not symbol or quantity <= 0:
            return "❌ Укажите символ и количество для продажи"
        
        # Проверяем доступность инструмента через новую интеграцию
        if self.finam_integration:
            ticker = symbol.split('@')[0] if '@' in symbol else symbol
            search_result = self.finam_integration.search_assets(ticker, limit=5)
            
            if search_result.get("success", False):
                assets = search_result.get("assets", [])
                exact_match = any(asset.get("symbol", "") == symbol for asset in assets)
                
                if not exact_match:
                    return f"❌ Инструмент {symbol} не найден в списке доступных для торговли"
                
                # Получаем текущую цену для информации
                quote_result = self.finam_integration.get_last_quote(symbol)
                current_price = "неизвестна"
                if quote_result.get("success", False):
                    current_price = quote_result.get("last_price", "неизвестна")
                
                if order_type == "market":
                    return f"💰 **Рыночный ордер на продажу {quantity} {symbol}**\n" \
                           f"Текущая цена: {current_price}₽\n" \
                           f"Примерная выручка: {float(current_price) * quantity if current_price != 'неизвестна' else 'неизвестна'}₽\n" \
                           f"⚠️  Для реального исполнения обратитесь к администратору.\n" \
                           f"📊 Ордер будет исполнен по рыночной цене."
                else:
                    return f"💡 Лимитный ордер на продажу {quantity} {symbol} по цене {price}₽\n" \
                           f"⚠️  Котировки недоступны для проверки цены.\n" \
                           f"Для подтверждения торговли обратитесь к администратору."
        
        # Fallback на старый метод
        if not self.finam_executor:
            return "❌ Finam API недоступен"
        
        result = self.finam_executor.execute_sell(symbol, quantity, price, order_type)
        return result.get("message", "❌ Ошибка создания ордера")
    
    def _execute_orders(self) -> str:
        """Получить список ордеров"""
        # Используем новую интеграцию если доступна
        if self.finam_integration:
            result = self.finam_integration.get_account_info()
            if result.get("success", False):
                orders = result.get("orders", [])
                if not orders:
                    return "📋 Активных ордеров нет"
                
                message_parts = [f"📋 **Активные ордера ({len(orders)}):**"]
                for order in orders:
                    order_id = order.get('order_id', 'N/A')
                    symbol = order.get('symbol', 'N/A')
                    side = order.get('side', 'N/A')
                    quantity = order.get('quantity', 'N/A')
                    price = order.get('price', 'N/A')
                    status = order.get('status', 'N/A')
                    
                    side_emoji = "🛒" if side == "buy" else "📉"
                    message_parts.append(f"   {side_emoji} {order_id}: {side} {symbol} {quantity} @ {price} ({status})")
                
                return "\n".join(message_parts)
            else:
                return f"❌ Ошибка получения ордеров: {result.get('error', 'Unknown error')}"
        
        # Fallback на старый метод
        if not self.finam_executor:
            return "❌ Finam API недоступен"
        
        result = self.finam_executor.execute_orders()
        return result.get("message", "❌ Ошибка получения ордеров")
    
    def _execute_cancel(self, command: Dict[str, Any]) -> str:
        """Отменить ордер"""
        order_id = command.get("order_id", "")
        
        if not order_id:
            return "❌ Укажите ID ордера для отмены"
        
        result = self.finam_executor.execute_cancel(order_id)
        return result.get("message", "❌ Ошибка отмены ордера")
    
    def _execute_multi(self, command: Dict[str, Any]) -> str:
        """Выполнить последовательность команд"""
        commands = command.get("commands", [])
        
        if not commands:
            return "❌ Не указаны команды для выполнения"
        
        logger.info(f"🔄 Выполнение {len(commands)} команд последовательно")
        
        results = []
        
        for i, cmd in enumerate(commands, 1):
            try:
                logger.info(f"📋 Команда {i}/{len(commands)}: {cmd.get('action', 'unknown')}")
                
                # Выполняем каждую команду через диспетчер (кроме multi для избежания рекурсии)
                action = cmd.get("action", "")
                
                if action == "multi":
                    cmd_result = "❌ Вложенные мультикоманды не поддерживаются"
                else:
                    cmd_result = self._execute_single_command(cmd)
                
                results.append(f"**Команда {i}:** {cmd_result}")
                
            except Exception as e:
                logger.error(f"❌ Ошибка выполнения команды {i}: {e}")
                results.append(f"**Команда {i}:** ❌ Ошибка: {str(e)}")
        
        # Объединяем результаты
        final_result = f"🔄 **Выполнено {len(commands)} команд:**\n\n"
        final_result += "\n\n".join(results)
        
        return final_result
    
    def shutdown(self):
        """Корректное завершение работы клиента"""
        logger.info("🛑 Завершение работы LLM Finam Client...")
        
        # Останавливаем автообновление токена
        stop_token_auto_update()
        
        logger.info("✅ LLM Finam Client завершен")
    
    def _execute_single_command(self, command: Dict[str, Any]) -> str:
        """Выполнение одной команды (для мультикоманд)"""
        action = command.get("action", "")
        
        # Проверяем наличие Finam executor
        if not self.finam_executor:
            return "❌ Finam API недоступен. Проверьте настройки и токен."
        
        try:
            if action == "quote":
                return self._execute_quote(command)
            elif action == "portfolio":
                return self._execute_portfolio()
            elif action == "buy":
                return self._execute_buy(command)
            elif action == "sell":
                return self._execute_sell(command)
            elif action == "orders":
                return self._execute_orders()
            elif action == "cancel":
                return self._execute_cancel(command)
            elif action == "bars":
                return self._execute_bars(command)
            elif action == "orderbook":
                return self._execute_orderbook(command)
            elif action == "trades":
                return self._execute_trades(command)
            elif action == "analyze":
                return self._execute_analysis(command)
            elif action == "chat":
                return command.get("message", "Чем могу помочь?")
            else:
                return f"❌ Неизвестная команда: {action}"
        
        except Exception as e:
            logger.error(f"❌ Ошибка выполнения команды {action}: {e}")
            return f"❌ Ошибка выполнения команды: {str(e)}"
    
    # ========== ВСПОМОГАТЕЛЬНЫЕ МЕТОДЫ ==========
    
    def get_portfolio_data(self) -> Dict[str, Any]:
        """Получить данные портфеля для отображения в UI"""
        # Используем новую интеграцию если доступна
        if self.finam_integration:
            result = self.finam_integration.get_account_info()
            if result.get("success", False):
                # Преобразуем в формат, ожидаемый GUI
                return {
                    "success": True,
                    "equity": result.get("equity", 0.0),
                    "cash": result.get("cash", 0.0),
                    "available_cash": result.get("cash", 0.0),  # Для простоты
                    "unrealized_pnl": result.get("unrealized_pnl", 0.0),
                    "positions": result.get("positions", [])
                }
            else:
                return {
                    "success": False,
                    "error": result.get("error", "Неизвестная ошибка")
                }
        
        # Fallback на старый метод
        if not self.finam_executor:
            return {
                "success": False,
                "error": "Finam API недоступен"
            }
        
        return self.finam_executor.execute_portfolio()
    
    def get_account_balance(self) -> tuple[float, float, float]:
        """
        Получить баланс счета
        
        Returns:
            (equity, cash, available_cash)
        """
        # Используем новую интеграцию если доступна
        if self.finam_integration:
            result = self.finam_integration.get_account_info()
            if result.get("success", False):
                return (
                    result.get("equity", 0.0),
                    result.get("cash", 0.0),
                    result.get("cash", 0.0)  # available_cash = cash для простоты
                )
        
        # Fallback на старый метод
        portfolio = self.get_portfolio_data()
        
        if not portfolio.get("success", False):
            return 0.0, 0.0, 0.0
        
        equity = portfolio.get("equity", 0.0)
        cash = portfolio.get("cash", 0.0)
        available_cash = portfolio.get("available_cash", 0.0)
        
        return equity, cash, available_cash
    
    def is_finam_connected(self) -> bool:
        """Проверить подключение к Finam API"""
        # Проверяем новую интеграцию
        if self.finam_integration:
            return True
        
        # Fallback на старый клиент
        if not self.finam_client:
            return False
        
        return self.finam_client.is_connected()
    
    def search_instruments(self, query: str) -> str:
        """
        Поиск инструментов по запросу
        
        Args:
            query: Поисковый запрос
            
        Returns:
            Отформатированный ответ с результатами поиска
        """
        try:
            if self.finam_integration:
                result = self.finam_integration.search_assets(query, limit=10)
                return result.get("message", "❌ Ошибка поиска инструментов")
            else:
                return "❌ Finam API недоступен для поиска инструментов"
        
        except Exception as e:
            logger.error(f"❌ Ошибка поиска инструментов: {e}")
            return f"❌ Ошибка поиска инструментов: {str(e)}"
    
    def get_available_instruments(self) -> str:
        """
        Получить список доступных инструментов
        
        Returns:
            Отформатированный ответ со списком инструментов
        """
        try:
            if self.finam_integration:
                result = self.finam_integration.get_assets_list(limit=20)
                return result.get("message", "❌ Ошибка получения списка инструментов")
            else:
                return "❌ Finam API недоступен для получения списка инструментов"
        
        except Exception as e:
            logger.error(f"❌ Ошибка получения списка инструментов: {e}")
            return f"❌ Ошибка получения списка инструментов: {str(e)}"
    
    def _execute_bars(self, command: Dict[str, Any]) -> str:
        """Получить свечи"""
        symbol = command.get("symbol", "")
        timeframe = command.get("timeframe", "TIME_FRAME_D")
        
        if not self.finam_executor:
            return "❌ Finam API недоступен"
        
        try:
            # Используем старый клиент для получения свечей
            result = self.finam_client.get_candles(symbol, timeframe)
            
            if "error" in result:
                return f"❌ Ошибка получения свечей {symbol}: {result.get('error', 'Unknown error')}"
            
            bars = result.get("bars", [])
            if not bars:
                return f"📊 Свечи для {symbol} не найдены"
            
            # Форматируем последние 5 свечей
            message_parts = [f"📊 **Свечи {symbol} ({timeframe})**"]
            for bar in bars[-5:]:  # Последние 5 свечей
                open_price = bar.get("open", 0)
                high_price = bar.get("high", 0)
                low_price = bar.get("low", 0)
                close_price = bar.get("close", 0)
                volume = bar.get("volume", 0)
                
                message_parts.append(
                    f"   O:{open_price:.2f} H:{high_price:.2f} L:{low_price:.2f} C:{close_price:.2f} V:{volume:,.0f}"
                )
            
            return "\n".join(message_parts)
        
        except Exception as e:
            logger.error(f"❌ Ошибка получения свечей: {e}")
            return f"❌ Ошибка получения свечей: {str(e)}"
    
    def _execute_trades(self, command: Dict[str, Any]) -> str:
        """Получить последние сделки"""
        symbol = command.get("symbol", "")
        
        if not self.finam_executor:
            return "❌ Finam API недоступен"
        
        try:
            # Используем старый клиент для получения сделок
            # Примечание: этот метод может не существовать в текущем клиенте
            # Возвращаем заглушку
            return f"📊 **Последние сделки {symbol}**\n   Функция в разработке. Используйте котировки для получения цены."
        
        except Exception as e:
            logger.error(f"❌ Ошибка получения сделок: {e}")
            return f"❌ Ошибка получения сделок: {str(e)}"


# Пример использования
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    # Создаём клиент
    client = LLMFinamClient()
    
    # Тестируем
    print("\n🧪 Тест 1: Котировка")
    response = client.process_message("Цена Сбербанка")
    print(response)
    
    print("\n🧪 Тест 2: Портфель")
    response = client.process_message("Мой портфель")
    print(response)
    
    print("\n🧪 Тест 3: Чат")
    response = client.process_message("Привет, как дела?")
    print(response)
