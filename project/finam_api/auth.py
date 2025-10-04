#!/usr/bin/env python3
"""
FINAM API - Авторизация
Получение JWT токена используя Secret Token
"""

import requests
import json
from typing import Optional, Dict, Any

class FinamAuth:
    """Класс для авторизации в FINAM API"""
    
    def __init__(self, base_url: str = "https://api.finam.ru"):
        self.base_url = base_url
        self.session = requests.Session()
    
    def get_jwt_token(self, secret_token: str) -> Optional[str]:
        """
        Получает JWT токен используя Secret Token
        
        Args:
            secret_token: Secret Token из портала FINAM
            
        Returns:
            JWT токен или None при ошибке
        """
        print("🔄 Получение JWT токена...")
        print(f"Secret Token: {secret_token[:50]}...")
        
        headers = {
            'Content-Type': 'application/json'
        }
        
        data = {
            'secret': secret_token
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
                response_text = response.text.strip()
                
                # Проверяем, возвращается ли JSON объект с токеном
                if response_text.startswith('{'):
                    response_json = json.loads(response_text)
                    jwt_token = response_json.get('token', '')
                else:
                    # Если просто строка, убираем кавычки
                    jwt_token = response_text.strip('"')
                
                print(f"✅ JWT токен получен (длина: {len(jwt_token)})")
                print(f"JWT: {jwt_token[:50]}...")
                return jwt_token
            else:
                print(f"❌ Ошибка получения JWT: {response.text}")
                return None
                
        except Exception as e:
            print(f"❌ Исключение: {e}")
            return None
    
    def test_jwt_token(self, jwt_token: str, account_id: str) -> bool:
        """
        Тестирует JWT токен
        
        Args:
            jwt_token: JWT токен для тестирования
            account_id: ID счета для тестирования
            
        Returns:
            True если токен работает, False иначе
        """
        print(f"🧪 Тестирование JWT токена с Account ID: {account_id}")
        
        headers = {
            'Authorization': jwt_token,
            'Accept': 'application/json'
        }
        
        try:
            response = self.session.get(
                f"{self.base_url}/v1/accounts/account_id",
                headers=headers,
                params={'account_id': account_id},
                timeout=30
            )
            
            print(f"Статус: {response.status_code}")
            
            if response.status_code == 200:
                print("✅ JWT токен работает!")
                return True
            else:
                print(f"❌ Ошибка теста: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Исключение при тестировании: {e}")
            return False

def main():
    """Основная функция для получения JWT токена"""
    
    # Читаем Secret Token из первой строки token.txt
    try:
        with open('../token.txt', 'r', encoding='utf-8') as f:
            secret_token = f.readline().strip()
        
        if not secret_token:
            print("❌ Secret Token не найден в token.txt")
            return
        
        # Создаем экземпляр авторизации
        auth = FinamAuth()
        
        # Получаем JWT токен
        jwt_token = auth.get_jwt_token(secret_token)
        
        if jwt_token:
            # Читаем существующий файл
            try:
                with open('../jwt_token.txt', 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Ищем и заменяем блок с токеном целиком
                import re
                # Паттерн для блока: {\n "token": "..."\n}
                pattern = r'\{\s*\n\s*"token":\s*"[^"]*"\s*\n\s*\}'
                replacement = '{\n "token": "' + jwt_token + '"\n}'
                new_content = re.sub(pattern, replacement, content, count=1)
                
                # Сохраняем обновленный файл
                with open('../jwt_token.txt', 'w', encoding='utf-8') as f:
                    f.write(new_content)
                print("💾 JWT токен обновлен в jwt_token.txt")
                
            except FileNotFoundError:
                # Если файла нет, создаем новый
                with open('../jwt_token.txt', 'w', encoding='utf-8') as f:
                    f.write(jwt_token)
                print("💾 JWT токен сохранен в jwt_token.txt")
        
    except Exception as e:
        print(f"❌ Ошибка: {e}")

if __name__ == "__main__":
    main()