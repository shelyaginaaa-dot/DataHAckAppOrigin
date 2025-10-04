#!/usr/bin/env python3
"""
FINAM API - Генерация секретного ключа
Создание секретного ключа для работы с FINAM API
"""

import requests
import json
import base64
from typing import Optional, Dict, Any
from datetime import datetime

class FinamSecretGenerator:
    """Класс для генерации секретного ключа FINAM API"""
    
    def __init__(self, base_url: str = "https://api.finam.ru"):
        self.base_url = base_url
        self.session = requests.Session()
    
    def decode_jwt_payload(self, jwt_token: str) -> Optional[Dict[str, Any]]:
        """Декодирует payload JWT токена"""
        try:
            parts = jwt_token.split('.')
            if len(parts) != 3:
                print("❌ Неверный формат JWT токена")
                return None
            
            payload = parts[1]
            missing_padding = len(payload) % 4
            if missing_padding:
                payload += '=' * (4 - missing_padding)
            
            decoded_bytes = base64.urlsafe_b64decode(payload)
            payload_data = json.loads(decoded_bytes.decode('utf-8'))
            return payload_data
            
        except Exception as e:
            print(f"❌ Ошибка декодирования JWT: {e}")
            return None
    
    def extract_secret_from_jwt(self, jwt_token: str) -> Optional[str]:
        """
        Извлекает секретный ключ из JWT токена
        
        Args:
            jwt_token: JWT токен
            
        Returns:
            Секретный ключ или None
        """
        print("🔍 Извлечение секретного ключа из JWT токена...")
        
        payload = self.decode_jwt_payload(jwt_token)
        if not payload:
            return None
        
        # Ищем секретный ключ в payload
        secrets = payload.get('secrets')
        if secrets:
            print(f"✅ Найден секретный ключ: {secrets}")
            return secrets
        
        # Ищем в других полях
        api_token_properties = payload.get('apiTokenProperties')
        if api_token_properties:
            print(f"✅ Найден API Token Properties: {api_token_properties}")
            return api_token_properties
        
        print("❌ Секретный ключ не найден в JWT токене")
        return None
    
    def test_secret_key(self, secret_key: str) -> bool:
        """
        Тестирует секретный ключ
        
        Args:
            secret_key: Секретный ключ для тестирования
            
        Returns:
            True если ключ работает, False иначе
        """
        print(f"\n🧪 Тестирование секретного ключа...")
        
        headers = {
            'Content-Type': 'application/json'
        }
        
        data = {
            'secret': secret_key
        }
        
        try:
            response = self.session.post(
                f"{self.base_url}/v1/sessions",
                headers=headers,
                json=data,
                timeout=30
            )
            
            print(f"Статус: {response.status_code}")
            
            if response.status_code == 200:
                jwt_token = response.text.strip('"')
                print(f"✅ Секретный ключ работает! Получен JWT: {jwt_token[:50]}...")
                return True
            else:
                print(f"❌ Ошибка тестирования: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Исключение при тестировании: {e}")
            return False
    
    def generate_secret_key(self, jwt_token: str) -> Optional[str]:
        """
        Генерирует секретный ключ на основе JWT токена
        
        Args:
            jwt_token: JWT токен
            
        Returns:
            Секретный ключ или None
        """
        print("🔧 Генерация секретного ключа...")
        
        # Извлекаем секретный ключ из JWT
        secret_key = self.extract_secret_from_jwt(jwt_token)
        
        if secret_key:
            # Тестируем ключ
            if self.test_secret_key(secret_key):
                return secret_key
        
        return None

def main():
    """Основная функция для генерации секретного ключа"""
    
    # Читаем JWT токен из token.txt (первая строка)
    try:
        with open('../token.txt', 'r', encoding='utf-8') as f:
            lines = [line.strip() for line in f.readlines() if line.strip()]
        
        jwt_token = lines[0]
        
        # Создаем экземпляр генератора
        generator = FinamSecretGenerator()
        
        # Генерируем секретный ключ
        secret_key = generator.generate_secret_key(jwt_token)
        
        if secret_key:
            print(f"\n🎉 Секретный ключ успешно сгенерирован!")
            print(f"Secret Key: {secret_key}")
            
            # Сохраняем в файл
            with open('../secret_key.txt', 'w', encoding='utf-8') as f:
                f.write(secret_key)
            print("💾 Секретный ключ сохранен в secret_key.txt")
        else:
            print("❌ Не удалось сгенерировать секретный ключ")
        
    except Exception as e:
        print(f"❌ Ошибка: {e}")

if __name__ == "__main__":
    main()