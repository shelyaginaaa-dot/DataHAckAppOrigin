#!/usr/bin/env python3
"""
Менеджер JWT токенов для FINAM API
Автоматически обновляет истёкшие токены
"""

import httpx
import json
import base64
from datetime import datetime, timedelta
from load_token import load_finam_token

class FinamJWTManager:
    """Менеджер JWT токенов для FINAM API"""
    
    def __init__(self):
        self.secret_token = None
        self.account_id = None
        self.jwt_token = None
        self.jwt_expires_at = None
        self.client = None
        
        # Загружаем конфигурацию
        self._load_config()
    
    def _load_config(self):
        """Загружает конфигурацию из token.txt"""
        secret_token, token_id, account_id = load_finam_token()
        
        if not secret_token:
            raise ValueError("Secret Token не загружен из token.txt!")
        
        self.secret_token = secret_token
        self.account_id = account_id
        
        print(f"✅ Конфигурация загружена:")
        print(f"   Account ID: {self.account_id}")
        print(f"   Secret Token: {self.secret_token[:30]}...")
    
    def _decode_jwt_payload(self, token):
        """Декодирует payload JWT токена"""
        try:
            parts = token.split('.')
            if len(parts) != 3:
                return None
            
            payload = parts[1]
            missing_padding = len(payload) % 4
            if missing_padding:
                payload += '=' * (4 - missing_padding)
            
            decoded = base64.urlsafe_b64decode(payload)
            return json.loads(decoded)
        except Exception:
            return None
    
    def _is_jwt_valid(self, token):
        """Проверяет, действителен ли JWT токен"""
        if not token:
            return False
        
        payload = self._decode_jwt_payload(token)
        if not payload:
            return False
        
        exp = payload.get('exp')
        if not exp:
            return False
        
        exp_time = datetime.fromtimestamp(exp)
        now = datetime.now()
        
        # Добавляем буфер в 1 минуту для безопасности
        buffer_time = now + timedelta(minutes=1)
        
        return exp_time > buffer_time
    
    def _get_fresh_jwt(self):
        """Получает свежий JWT токен"""
        print("🔄 Получение свежего JWT токена...")
        
        try:
            if not self.client:
                self.client = httpx.Client(http2=True, timeout=15.0)
            
            response = self.client.post(
                "https://api.finam.ru/v1/sessions",
                json={"secret": self.secret_token}
            )
            
            if response.status_code != 200:
                print(f"❌ Ошибка получения JWT: {response.status_code}")
                print(response.text)
                return None
            
            jwt_data = response.json()
            jwt_token = jwt_data.get('token', '')
            
            if not jwt_token:
                print("❌ JWT токен пустой в ответе!")
                return None
            
            # Анализируем JWT
            payload = self._decode_jwt_payload(jwt_token)
            if payload:
                exp = payload.get('exp')
                if exp:
                    self.jwt_expires_at = datetime.fromtimestamp(exp)
                    remaining = self.jwt_expires_at - datetime.now()
                    print(f"✅ JWT получен, действителен {remaining.seconds // 60} минут")
                else:
                    print("⚠️  Не удалось определить время истечения JWT")
            
            return jwt_token
            
        except Exception as e:
            print(f"💥 Ошибка получения JWT: {e}")
            return None
    
    def get_valid_jwt(self):
        """Возвращает действительный JWT токен, обновляя его при необходимости"""
        
        # Проверяем текущий токен
        if self.jwt_token and self._is_jwt_valid(self.jwt_token):
            return self.jwt_token
        
        # Получаем новый токен
        self.jwt_token = self._get_fresh_jwt()
        return self.jwt_token
    
    def make_request(self, method, url, **kwargs):
        """Выполняет HTTP запрос с автоматическим обновлением JWT"""
        
        # Получаем действительный JWT
        jwt_token = self.get_valid_jwt()
        if not jwt_token:
            raise Exception("Не удалось получить действительный JWT токен")
        
        # Добавляем заголовки авторизации
        headers = kwargs.get('headers', {})
        headers['Authorization'] = f'Bearer {jwt_token}'
        headers['Content-Type'] = 'application/json'
        kwargs['headers'] = headers
        
        # Выполняем запрос
        if not self.client:
            self.client = httpx.Client(http2=True, timeout=15.0)
        
        try:
            if method.upper() == 'GET':
                response = self.client.get(url, **kwargs)
            elif method.upper() == 'POST':
                response = self.client.post(url, **kwargs)
            elif method.upper() == 'PUT':
                response = self.client.put(url, **kwargs)
            elif method.upper() == 'DELETE':
                response = self.client.delete(url, **kwargs)
            else:
                raise ValueError(f"Неподдерживаемый HTTP метод: {method}")
            
            return response
            
        except Exception as e:
            print(f"💥 Ошибка выполнения запроса: {e}")
            raise
    
    def test_connection(self):
        """Тестирует подключение к FINAM API"""
        
        print("🧪 ТЕСТ ПОДКЛЮЧЕНИЯ К FINAM API")
        print("=" * 50)
        
        endpoints_to_test = [
            {
                "name": f"Данные счёта {self.account_id}",
                "url": f"https://api.finam.ru/v1/accounts/{self.account_id}",
                "method": "GET"
            },
            {
                "name": "Список инструментов",
                "url": "https://api.finam.ru/v1/assets",
                "method": "GET"
            },
            {
                "name": "Позиции",
                "url": f"https://api.finam.ru/v1/positions/{self.account_id}",
                "method": "GET"
            }
        ]
        
        results = {}
        
        for endpoint in endpoints_to_test:
            print(f"\n🔍 {endpoint['name']}...")
            
            try:
                response = self.make_request(
                    endpoint['method'],
                    endpoint['url']
                )
                
                results[endpoint['name']] = {
                    'status': response.status_code,
                    'success': response.status_code == 200,
                    'response': response.text[:300] + "..." if len(response.text) > 300 else response.text
                }
                
                if response.status_code == 200:
                    print(f"   ✅ {response.status_code} - OK")
                    try:
                        data = response.json()
                        if isinstance(data, list):
                            print(f"   📊 Получено {len(data)} записей")
                        elif isinstance(data, dict):
                            print(f"   📊 Получен объект с ключами: {list(data.keys())[:5]}")
                    except:
                        print(f"   📊 Получен текст: {response.text[:100]}...")
                else:
                    print(f"   ❌ {response.status_code} - {response.text[:100]}...")
                    
            except Exception as e:
                print(f"   💥 Ошибка: {e}")
                results[endpoint['name']] = {
                    'status': 'ERROR',
                    'success': False,
                    'response': str(e)
                }
        
        # Сводка результатов
        print(f"\n📊 СВОДКА РЕЗУЛЬТАТОВ:")
        print("=" * 50)
        
        successful = 0
        total = len(results)
        
        for name, result in results.items():
            status = "✅" if result['success'] else "❌"
            print(f"{status} {name}: {result['status']}")
            if result['success']:
                successful += 1
        
        print(f"\n🎯 ИТОГО: {successful}/{total} эндпоинтов работают")
        
        return successful > 0
    
    def close(self):
        """Закрывает HTTP клиент"""
        if self.client:
            self.client.close()

def main():
    """Главная функция для тестирования"""
    
    try:
        # Создаем менеджер JWT
        jwt_manager = FinamJWTManager()
        
        # Тестируем подключение
        success = jwt_manager.test_connection()
        
        if success:
            print(f"\n🎉 ПОДКЛЮЧЕНИЕ РАБОТАЕТ!")
        else:
            print(f"\n💥 ПОДКЛЮЧЕНИЕ НЕ РАБОТАЕТ!")
        
    except Exception as e:
        print(f"💥 Критическая ошибка: {e}")
    finally:
        if 'jwt_manager' in locals():
            jwt_manager.close()

if __name__ == "__main__":
    main()