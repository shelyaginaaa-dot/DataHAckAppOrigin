#!/usr/bin/env python3
"""
Проверка Secret Token для FINAM API
"""

import httpx
import json
from load_token import load_finam_token

def check_secret_token():
    """Проверяет Secret Token и процесс аутентификации"""
    
    print("🔍 ПРОВЕРКА SECRET TOKEN")
    print("=" * 50)
    
    # Загружаем токены
    secret_token, token_id, account_id = load_finam_token()
    
    if not secret_token:
        print("❌ Secret Token не загружен!")
        return
    
    print(f"✅ Secret Token загружен:")
    print(f"   Длина: {len(secret_token)} символов")
    print(f"   Первые 50: {secret_token[:50]}...")
    print(f"   Последние 50: ...{secret_token[-50:]}")
    print(f"   Token ID: {token_id}")
    print(f"   Account ID: {account_id}")
    
    # Проверяем структуру Secret Token
    print(f"\n🔍 АНАЛИЗ SECRET TOKEN:")
    
    # Проверяем, является ли это JWT
    if secret_token.count('.') == 2:
        print("   ✅ Это JWT токен (3 части)")
        
        # Декодируем для анализа
        try:
            import base64
            parts = secret_token.split('.')
            
            # Header
            header = parts[0]
            missing_padding = len(header) % 4
            if missing_padding:
                header += '=' * (4 - missing_padding)
            
            decoded_header = base64.urlsafe_b64decode(header)
            header_data = json.loads(decoded_header)
            
            print(f"   📋 Header:")
            print(f"      Алгоритм: {header_data.get('alg', 'N/A')}")
            print(f"      Тип: {header_data.get('typ', 'N/A')}")
            print(f"      Key ID: {header_data.get('kid', 'N/A')}")
            
            # Payload
            payload = parts[1]
            missing_padding = len(payload) % 4
            if missing_padding:
                payload += '=' * (4 - missing_padding)
            
            decoded_payload = base64.urlsafe_b64decode(payload)
            payload_data = json.loads(decoded_payload)
            
            print(f"   📋 Payload:")
            print(f"      Тип: {payload_data.get('type', 'N/A')}")
            print(f"      Область: {payload_data.get('area', 'N/A')}")
            print(f"      Issuer: {payload_data.get('iss', 'N/A')}")
            
            # Проверяем срок действия
            exp = payload_data.get('exp')
            if exp:
                from datetime import datetime
                exp_time = datetime.fromtimestamp(exp)
                now = datetime.now()
                if exp_time > now:
                    remaining = exp_time - now
                    print(f"      ✅ Действителен ещё: {remaining.days} дней {remaining.seconds // 3600} часов")
                else:
                    print(f"      ❌ Истёк: {exp_time}")
            
        except Exception as e:
            print(f"   ❌ Ошибка декодирования: {e}")
    else:
        print("   ⚠️  Это НЕ JWT токен")
        print("   Возможно, это Secret Key для обмена на JWT")
    
    # Тестируем обмен на JWT
    print(f"\n🔄 ТЕСТ ОБМЕНА НА JWT:")
    
    try:
        with httpx.Client(http2=True, timeout=15.0) as client:
            
            # Пробуем разные варианты запроса
            test_requests = [
                {
                    "name": "Стандартный запрос",
                    "data": {"secret": secret_token}
                },
                {
                    "name": "С дополнительными полями",
                    "data": {
                        "secret": secret_token,
                        "accountId": account_id
                    }
                }
            ]
            
            for test in test_requests:
                print(f"\n   🧪 {test['name']}...")
                
                try:
                    response = client.post(
                        "https://api.finam.ru/v1/sessions",
                        json=test['data']
                    )
                    
                    print(f"      Статус: {response.status_code}")
                    
                    if response.status_code == 200:
                        print(f"      ✅ УСПЕХ!")
                        jwt_data = response.json()
                        jwt_token = jwt_data.get('token', '')
                        
                        if jwt_token:
                            print(f"      JWT длина: {len(jwt_token)}")
                            
                            # Тестируем JWT
                            print(f"      🧪 Тест JWT...")
                            
                            headers = {
                                "Authorization": f"Bearer {jwt_token}",
                                "Content-Type": "application/json"
                            }
                            
                            test_response = client.get(
                                f"https://api.finam.ru/v1/accounts/{account_id}",
                                headers=headers
                            )
                            
                            print(f"      Тест статус: {test_response.status_code}")
                            
                            if test_response.status_code == 200:
                                print(f"      ✅ JWT работает!")
                            else:
                                print(f"      ❌ JWT не работает: {test_response.text[:100]}...")
                        else:
                            print(f"      ❌ JWT токен пустой")
                    else:
                        print(f"      ❌ Ошибка: {response.text[:200]}...")
                        
                except Exception as e:
                    print(f"      💥 Исключение: {e}")
    
    except Exception as e:
        print(f"💥 Критическая ошибка: {e}")

if __name__ == "__main__":
    check_secret_token()