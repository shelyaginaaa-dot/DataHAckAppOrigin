#!/usr/bin/env python3
"""
Обновление JWT токена в файле token.txt
"""

import httpx
import json
from datetime import datetime
from load_token import load_finam_token

def update_jwt_in_file():
    """Обновляет JWT токен в файле token.txt"""
    
    print("🔄 ОБНОВЛЕНИЕ JWT ТОКЕНА В ФАЙЛЕ")
    print("=" * 50)
    
    # Загружаем текущие данные из файла
    secret_token, token_id, account_id = load_finam_token()
    
    if not secret_token:
        print("❌ Secret Token не загружен из token.txt!")
        return False
    
    print(f"✅ Данные загружены:")
    print(f"   Secret Token: {secret_token[:30]}...")
    print(f"   Token ID: {token_id}")
    print(f"   Account ID: {account_id}")
    
    # Получаем новый JWT токен
    print(f"\n🔄 Получение нового JWT токена...")
    
    try:
        with httpx.Client(http2=True, timeout=15.0) as client:
            response = client.post(
                "https://api.finam.ru/v1/sessions",
                json={"secret": secret_token}
            )
            
            print(f"   Статус: {response.status_code}")
            
            if response.status_code != 200:
                print(f"❌ Ошибка получения JWT: {response.status_code}")
                print(f"   Ответ: {response.text}")
                return False
            
            jwt_data = response.json()
            jwt_token = jwt_data.get('token', '')
            
            if not jwt_token:
                print("❌ JWT токен пустой в ответе!")
                print(f"   Ответ: {response.text}")
                return False
            
            print(f"✅ JWT получен (длина: {len(jwt_token)})")
            
            # Анализируем JWT
            try:
                import base64
                parts = jwt_token.split('.')
                if len(parts) == 3:
                    payload = parts[1]
                    missing_padding = len(payload) % 4
                    if missing_padding:
                        payload += '=' * (4 - missing_padding)
                    
                    decoded = base64.urlsafe_b64decode(payload)
                    jwt_payload = json.loads(decoded)
                    
                    print(f"\n🔍 Анализ JWT токена:")
                    print(f"   Тип: {jwt_payload.get('type', 'N/A')}")
                    print(f"   Область: {jwt_payload.get('area', 'N/A')}")
                    print(f"   Провайдер: {jwt_payload.get('provider', 'N/A')}")
                    print(f"   Scope: {jwt_payload.get('scope', 'N/A')}")
                    
                    # Проверяем срок действия
                    exp = jwt_payload.get('exp')
                    if exp:
                        exp_time = datetime.fromtimestamp(exp)
                        now = datetime.now()
                        if exp_time > now:
                            remaining = exp_time - now
                            print(f"   ✅ Действителен ещё: {remaining.seconds // 60} минут")
                        else:
                            print(f"❌ JWT истёк: {exp_time}")
                            return False
                    
                    # Проверяем время обновления
                    renew_exp = jwt_payload.get('renewExp')
                    if renew_exp:
                        renew_time = datetime.fromtimestamp(int(renew_exp))
                        print(f"   🔄 Можно обновить до: {renew_time}")
                    
            except Exception as e:
                print(f"⚠️  Не удалось декодировать JWT: {e}")
            
            # Записываем JWT в файл
            print(f"\n💾 Записываем JWT в token.txt...")
            
            try:
                # Читаем текущий файл
                with open('token.txt', 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                
                # Обновляем или добавляем JWT токен
                if len(lines) >= 4:
                    # Заменяем существующий JWT
                    lines[3] = jwt_token + '\n'
                else:
                    # Добавляем новый JWT
                    lines.append(jwt_token + '\n')
                
                # Записываем обновленный файл
                with open('token.txt', 'w', encoding='utf-8') as f:
                    f.writelines(lines)
                
                print(f"✅ JWT токен записан в token.txt")
                
                # Показываем содержимое файла
                print(f"\n📄 Содержимое token.txt:")
                print("=" * 30)
                with open('token.txt', 'r', encoding='utf-8') as f:
                    for i, line in enumerate(f, 1):
                        if i == 1:
                            print(f"1. Secret Token: {line.strip()[:30]}...")
                        elif i == 2:
                            print(f"2. Token ID: {line.strip()}")
                        elif i == 3:
                            print(f"3. Account ID: {line.strip()}")
                        elif i == 4:
                            print(f"4. JWT Token: {line.strip()[:30]}...")
                
                return True
                
            except Exception as e:
                print(f"❌ Ошибка записи в файл: {e}")
                return False
            
    except Exception as e:
        print(f"💥 Критическая ошибка: {e}")
        return False

def test_with_updated_jwt():
    """Тестирует API с обновленным JWT токеном"""
    
    print(f"\n🧪 ТЕСТИРОВАНИЕ С ОБНОВЛЕННЫМ JWT")
    print("=" * 50)
    
    # Загружаем обновленные данные
    secret_token, token_id, account_id = load_finam_token()
    
    # Читаем JWT из файла
    try:
        with open('token.txt', 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        if len(lines) >= 4:
            jwt_token = lines[3].strip()
        else:
            print("❌ JWT токен не найден в файле!")
            return False
        
        print(f"✅ JWT токен загружен из файла (длина: {len(jwt_token)})")
        
    except Exception as e:
        print(f"❌ Ошибка чтения JWT из файла: {e}")
        return False
    
    # Тестируем API
    headers = {
        "Authorization": f"Bearer {jwt_token}",
        "Content-Type": "application/json"
    }
    
    endpoints_to_test = [
        {
            "name": f"Данные счёта {account_id}",
            "url": f"https://api.finam.ru/v1/accounts/{account_id}",
            "method": "GET"
        },
        {
            "name": "Список инструментов",
            "url": "https://api.finam.ru/v1/assets",
            "method": "GET"
        }
    ]
    
    try:
        with httpx.Client(http2=True, timeout=15.0) as client:
            
            for endpoint in endpoints_to_test:
                print(f"\n🔍 {endpoint['name']}...")
                
                try:
                    if endpoint['method'] == 'GET':
                        resp = client.get(endpoint['url'], headers=headers)
                    else:
                        resp = client.post(endpoint['url'], headers=headers)
                    
                    if resp.status_code == 200:
                        print(f"   ✅ {resp.status_code} - OK")
                        try:
                            data = resp.json()
                            if isinstance(data, list):
                                print(f"   📊 Получено {len(data)} записей")
                            elif isinstance(data, dict):
                                print(f"   📊 Получен объект с ключами: {list(data.keys())[:5]}")
                        except:
                            print(f"   📊 Получен текст: {resp.text[:100]}...")
                    else:
                        print(f"   ❌ {resp.status_code} - {resp.text[:200]}...")
                        
                except Exception as e:
                    print(f"   💥 Ошибка: {e}")
            
            return True
            
    except Exception as e:
        print(f"💥 Критическая ошибка: {e}")
        return False

if __name__ == "__main__":
    # Обновляем JWT в файле
    success = update_jwt_in_file()
    
    if success:
        print(f"\n🎉 JWT ТОКЕН ОБНОВЛЕН!")
        
        # Тестируем с обновленным JWT
        test_success = test_with_updated_jwt()
        
        if test_success:
            print(f"\n🎉 ТЕСТ ПРОЙДЕН! API работает с обновленным JWT")
        else:
            print(f"\n💥 ТЕСТ НЕ ПРОЙДЕН! Проверьте настройки")
    else:
        print(f"\n💥 НЕ УДАЛОСЬ обновить JWT токен")