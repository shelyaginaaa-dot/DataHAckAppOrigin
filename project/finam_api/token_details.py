#!/usr/bin/env python3
"""
FINAM API - Детали токена
Анализ JWT токена и получение информации о счетах
"""

import requests
import json
import base64
from typing import Optional, Dict, Any, List
from datetime import datetime

class FinamTokenDetails:
    """Класс для работы с деталями токена FINAM API"""
    
    def __init__(self, base_url: str = "https://api.finam.ru"):
        self.base_url = base_url
        self.session = requests.Session()
    
    def decode_jwt_payload(self, jwt_token: str) -> Optional[Dict[str, Any]]:
        """
        Декодирует payload JWT токена
        
        Args:
            jwt_token: JWT токен
            
        Returns:
            Декодированный payload или None при ошибке
        """
        try:
            # JWT состоит из трех частей, разделенных точками
            parts = jwt_token.split('.')
            if len(parts) != 3:
                print("❌ Неверный формат JWT токена")
                return None
            
            # Декодируем payload (вторая часть)
            payload = parts[1]
            
            # Добавляем padding если нужно
            missing_padding = len(payload) % 4
            if missing_padding:
                payload += '=' * (4 - missing_padding)
            
            # Декодируем base64
            decoded_bytes = base64.urlsafe_b64decode(payload)
            payload_data = json.loads(decoded_bytes.decode('utf-8'))
            
            return payload_data
            
        except Exception as e:
            print(f"❌ Ошибка декодирования JWT: {e}")
            return None
    
    def analyze_jwt_token(self, jwt_token: str) -> None:
        """
        Анализирует JWT токен и выводит информацию
        
        Args:
            jwt_token: JWT токен для анализа
        """
        print("🔍 Анализ JWT токена...")
        print(f"JWT: {jwt_token[:50]}...")
        
        payload = self.decode_jwt_payload(jwt_token)
        if not payload:
            return
        
        print("\n📊 Информация о токене:")
        print(f"   Тип: {payload.get('type', 'N/A')}")
        print(f"   Область: {payload.get('area', 'N/A')}")
        print(f"   Провайдер: {payload.get('provider', 'N/A')}")
        print(f"   Scope: {payload.get('scope', 'N/A')}")
        print(f"   Key ID: {payload.get('keyId', 'N/A')}")
        
        # Время создания и истечения
        created = payload.get('created')
        exp = payload.get('exp')
        renew_exp = payload.get('renewExp')
        
        if created:
            created_time = datetime.fromtimestamp(int(created))
            print(f"   Создан: {created_time.strftime('%Y-%m-%d %H:%M:%S')}")
        
        if exp:
            exp_time = datetime.fromtimestamp(int(exp))
            now = datetime.now()
            remaining = exp_time - now
            print(f"   Истекает: {exp_time.strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"   Осталось: {remaining}")
        
        if renew_exp:
            renew_time = datetime.fromtimestamp(int(renew_exp))
            print(f"   Обновление до: {renew_time.strftime('%Y-%m-%d %H:%M:%S')}")
    
    def get_accounts(self, jwt_token: str) -> Optional[List[Dict[str, Any]]]:
        """
        Получает список счетов
        
        Args:
            jwt_token: JWT токен
            
        Returns:
            Список счетов или None при ошибке
        """
        print("\n🔍 Получение списка счетов...")
        
        headers = {
            'Authorization': jwt_token,
            'Accept': 'application/json'
        }
        
        try:
            response = self.session.get(
                f"{self.base_url}/v1/accounts",
                headers=headers,
                timeout=30
            )
            
            print(f"Статус: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                accounts = data.get('accounts', [])
                print(f"✅ Найдено счетов: {len(accounts)}")
                
                for i, account in enumerate(accounts, 1):
                    print(f"\n   Счет #{i}:")
                    print(f"     ID: {account.get('account_id', 'N/A')}")
                    print(f"     Тип: {account.get('type', 'N/A')}")
                    print(f"     Статус: {account.get('status', 'N/A')}")
                    print(f"     Equity: {account.get('equity', 'N/A')}")
                    print(f"     Cash: {account.get('cash', 'N/A')}")
                
                return accounts
            else:
                print(f"❌ Ошибка получения счетов: {response.text}")
                return None
                
        except Exception as e:
            print(f"❌ Исключение при получении счетов: {e}")
            return None
    
    def get_account_details(self, jwt_token: str, account_id: str) -> Optional[Dict[str, Any]]:
        """
        Получает детали конкретного счета
        
        Args:
            jwt_token: JWT токен
            account_id: ID счета
            
        Returns:
            Детали счета или None при ошибке
        """
        print(f"\n🔍 Получение деталей счета: {account_id}")
        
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
                account_data = response.json()
                print("✅ Детали счета получены:")
                print(f"   ID: {account_data.get('account_id', 'N/A')}")
                print(f"   Тип: {account_data.get('type', 'N/A')}")
                print(f"   Статус: {account_data.get('status', 'N/A')}")
                print(f"   Equity: {account_data.get('equity', 'N/A')}")
                print(f"   Cash: {account_data.get('cash', 'N/A')}")
                print(f"   Unrealized P&L: {account_data.get('unrealized_profit', 'N/A')}")
                
                return account_data
            else:
                print(f"❌ Ошибка получения деталей счета: {response.text}")
                return None
                
        except Exception as e:
            print(f"❌ Исключение при получении деталей счета: {e}")
            return None

def main():
    """Основная функция для получения деталей токена"""
    
    # Читаем JWT токен из jwt_token.txt
    try:
        with open('../jwt_token.txt', 'r', encoding='utf-8') as f:
            jwt_token = f.read().strip()
        
        if not jwt_token:
            print("❌ JWT токен не найден в jwt_token.txt")
            return
        
        # Создаем экземпляр для работы с деталями токена
        token_details = FinamTokenDetails()
        
        # Анализируем токен
        token_details.analyze_jwt_token(jwt_token)
        
        # Получаем список счетов
        accounts = token_details.get_accounts(jwt_token)
        
        # Сохраняем всю информацию в файл
        with open('../jwt_token.txt', 'w', encoding='utf-8') as f:
            f.write(f"JWT_TOKEN:\n{jwt_token}\n\n")
            
            # Анализ токена
            payload = token_details.decode_jwt_payload(jwt_token)
            if payload:
                f.write("TOKEN_INFO:\n")
                f.write(f"Type: {payload.get('type', 'N/A')}\n")
                f.write(f"Area: {payload.get('area', 'N/A')}\n")
                f.write(f"Key ID: {payload.get('keyId', 'N/A')}\n")
                f.write(f"Scope: {payload.get('scope', 'N/A')}\n")
                f.write(f"Created: {payload.get('created', 'N/A')}\n")
                f.write(f"Expires: {payload.get('exp', 'N/A')}\n")
                f.write(f"Renew Exp: {payload.get('renewExp', 'N/A')}\n\n")
            
            # Информация о счетах
            if accounts and len(accounts) > 0:
                f.write("ACCOUNTS:\n")
                for i, account in enumerate(accounts, 1):
                    f.write(f"Account #{i}:\n")
                    f.write(f"  ID: {account.get('account_id', 'N/A')}\n")
                    f.write(f"  Type: {account.get('type', 'N/A')}\n")
                    f.write(f"  Status: {account.get('status', 'N/A')}\n")
                    f.write(f"  Equity: {account.get('equity', 'N/A')}\n")
                    f.write(f"  Cash: {account.get('cash', 'N/A')}\n\n")
                
                # Детали первого счета
                first_account_id = accounts[0].get('account_id')
                if first_account_id:
                    f.write(f"ACCOUNT_ID: {first_account_id}\n\n")
                    
                    account_details = token_details.get_account_details(jwt_token, first_account_id)
                    if account_details:
                        f.write("FIRST_ACCOUNT_DETAILS:\n")
                        f.write(f"ID: {account_details.get('account_id', 'N/A')}\n")
                        f.write(f"Type: {account_details.get('type', 'N/A')}\n")
                        f.write(f"Status: {account_details.get('status', 'N/A')}\n")
                        f.write(f"Equity: {account_details.get('equity', 'N/A')}\n")
                        f.write(f"Cash: {account_details.get('cash', 'N/A')}\n")
                        f.write(f"Unrealized P&L: {account_details.get('unrealized_profit', 'N/A')}\n")
        
        print("💾 Информация сохранена в jwt_token.txt")
        
    except Exception as e:
        print(f"❌ Ошибка: {e}")

if __name__ == "__main__":
    main()