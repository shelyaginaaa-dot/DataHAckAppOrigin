#!/usr/bin/env python3
"""
Экспорт данных для тестирования в Postman
"""

import httpx
import json
from load_token import load_finam_token

# Загружаем токен
secret_token, token_id, account_id = load_finam_token()

if not secret_token:
    print("❌ Токен не загружен из token.txt!")
    exit(1)

print("=" * 70)
print("📋 ДАННЫЕ ДЛЯ POSTMAN")
print("=" * 70)

print("\n" + "=" * 70)
print("✅ ШАГ 1: Получение JWT (этот запрос работает)")
print("=" * 70)
print("\nMethod: POST")
print("URL: https://api.finam.ru/v1/sessions")
print("\nHeaders:")
print("  Content-Type: application/json")
print("\nBody (raw JSON):")
print(json.dumps({"secret": secret_token}, indent=2))
print("\n💾 Secret Token для копирования:")
print(secret_token)

# Получаем JWT
print("\n" + "=" * 70)
print("🔄 Получаю JWT...")
print("=" * 70)

try:
    with httpx.Client(http2=True, timeout=10.0) as client:
        response = client.post(
            "https://api.finam.ru/v1/sessions",
            json={"secret": secret_token}
        )
        
        if response.status_code == 200:
            data = response.json()
            jwt_token = data.get('token', '')
            
            print(f"✅ JWT получен! (длина: {len(jwt_token)} символов)")
            print(f"\n💾 JWT для копирования:")
            print(jwt_token)
            
            # Теперь второй запрос
            print("\n" + "=" * 70)
            print("❌ ШАГ 2: Запрос счёта (этот запрос НЕ работает)")
            print("=" * 70)
            print(f"\nMethod: GET")
            print(f"URL: https://api.finam.ru/v1/accounts/{account_id}")
            print(f"\nHeaders:")
            print(f"  Authorization: Bearer {jwt_token[:50]}...")
            print(f"  Content-Type: application/json")
            
            print(f"\n💾 Authorization header для копирования:")
            print(f"Bearer {jwt_token}")
            
            print("\n" + "=" * 70)
            print("🧪 ИНСТРУКЦИЯ ДЛЯ POSTMAN:")
            print("=" * 70)
            print("""
1. Создай новый Request

2. ШАГ 1 - Получение JWT:
   - Method: POST
   - URL: https://api.finam.ru/v1/sessions
   - Headers tab:
     * Content-Type: application/json
   - Body tab → raw → JSON:
     * Вставь JSON выше с secret
   - Нажми Send
   - Скопируй "token" из ответа

3. ШАГ 2 - Запрос счёта:
   - Method: GET
   - URL: https://api.finam.ru/v1/accounts/385123
   - Headers tab:
     * Authorization: Bearer <вставь JWT из шага 1>
     * Content-Type: application/json
   - Нажми Send
   - Смотри ошибку!

⚠️ ВАЖНО: В Postman Settings:
   - Включи HTTP/2: Settings → General → HTTP Version → HTTP/2
            """)
            
        else:
            print(f"❌ Не удалось получить JWT: {response.status_code}")
            print(response.text)

except Exception as e:
    print(f"❌ Ошибка: {e}")

print("\n" + "=" * 70)
print("📊 ДАННЫЕ СЧЁТА:")
print("=" * 70)
print(f"Account ID: {account_id}")
print(f"Token ID: {token_id}")
