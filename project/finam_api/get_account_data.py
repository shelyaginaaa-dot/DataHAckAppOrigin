#!/usr/bin/env python3
"""
FINAM API - Получение базовых данных счета
Получение информации о счете по account_id
"""

import requests
import json
from typing import Optional, Dict, Any

class FinamAccountData:
    """Класс для получения данных счета FINAM API"""
    
    def __init__(self, base_url: str = "https://api.finam.ru"):
        self.base_url = base_url
        self.session = requests.Session()
    
    def get_account_data(self, jwt_token: str, account_id: str) -> Optional[Dict[str, Any]]:
        """
        Получает данные счета по account_id
        
        Args:
            jwt_token: JWT токен
            account_id: ID счета (например, TRQD05:514669)
            
        Returns:
            Данные счета или None при ошибке
        """
        print(f"🔍 Получение данных счета: {account_id}")
        
        headers = {
            'Authorization': jwt_token,
            'Accept': 'application/json'
        }
        
        # Правильный формат URL с account_id в query параметре
        url = f"{self.base_url}/v1/accounts/account_id?account_id={account_id}"
        
        try:
            response = self.session.get(
                url,
                headers=headers,
                timeout=30
            )
            
            print(f"Статус: {response.status_code}")
            
            if response.status_code == 200:
                account_data = response.json()
                print("✅ Данные счета получены:")
                print(f"   ID: {account_data.get('account_id', 'N/A')}")
                print(f"   Тип: {account_data.get('type', 'N/A')}")
                print(f"   Статус: {account_data.get('status', 'N/A')}")
                print(f"   Equity: {account_data.get('equity', 'N/A')}")
                print(f"   Cash: {account_data.get('cash', 'N/A')}")
                print(f"   Unrealized P&L: {account_data.get('unrealized_profit', 'N/A')}")
                
                return account_data
            else:
                print(f"❌ Ошибка получения данных счета: {response.text}")
                return None
                
        except Exception as e:
            print(f"❌ Исключение при получении данных счета: {e}")
            return None
    
    def get_positions(self, jwt_token: str, account_id: str) -> Optional[list]:
        """
        Получает позиции по счету (они уже включены в get_account_data)
        
        Args:
            jwt_token: JWT токен
            account_id: ID счета
            
        Returns:
            Список позиций или None при ошибке
        """
        print(f"🔍 Позиции уже получены в данных счета: {account_id}")
        print("ℹ️ Позиции включены в основной запрос GET /v1/accounts/{account_id}")
        return []  # Позиции уже в основном ответе
    
    def get_orders(self, jwt_token: str, account_id: str) -> Optional[list]:
        """
        Получает заявки по счету
        
        Args:
            jwt_token: JWT токен
            account_id: ID счета
            
        Returns:
            Список заявок или None при ошибке
        """
        print(f"🔍 Получение заявок счета: {account_id}")
        
        headers = {
            'Authorization': jwt_token,
            'Accept': 'application/json'
        }
        
        try:
            # Правильный URL согласно документации: GET /v1/accounts/{account_id}/orders
            response = self.session.get(
                f"{self.base_url}/v1/accounts/{account_id}/orders",
                headers=headers,
                timeout=30
            )
            
            print(f"Статус: {response.status_code}")
            
            if response.status_code == 200:
                orders = response.json()
                print(f"✅ Найдено заявок: {len(orders.get('orders', []))}")
                return orders.get('orders', [])
            else:
                print(f"❌ Ошибка получения заявок: {response.text}")
                return None
                
        except Exception as e:
            print(f"❌ Исключение при получении заявок: {e}")
            return None
    
    def get_assets(self, jwt_token: str) -> Optional[list]:
        """
        Получает список ассетов
        
        Args:
            jwt_token: JWT токен
            
        Returns:
            Список ассетов или None при ошибке
        """
        print(f"🔍 Получение списка ассетов")
        
        headers = {
            'Authorization': jwt_token,
            'Accept': 'application/json'
        }
        
        try:
            # Правильный URL согласно документации: GET /v1/assets (без scope)
            response = self.session.get(
                f"{self.base_url}/v1/assets",
                headers=headers,
                timeout=30
            )
            
            print(f"Статус: {response.status_code}")
            
            if response.status_code == 200:
                assets = response.json()
                print(f"✅ Найдено ассетов: {len(assets.get('assets', []))}")
                return assets.get('assets', [])
            else:
                print(f"❌ Ошибка получения ассетов: {response.text}")
                return None
                
        except Exception as e:
            print(f"❌ Исключение при получении ассетов: {e}")
            return None

def main():
    """Основная функция для получения базовых данных счета"""
    
    # Читаем JWT токен из jwt_token.txt
    try:
        with open('../jwt_token.txt', 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Извлекаем JWT токен из файла (ищем в JSON объекте)
        jwt_token = None
        try:
            # Ищем JSON объект с токеном
            import re
            token_match = re.search(r'"token":\s*"([^"]+)"', content)
            if token_match:
                jwt_token = token_match.group(1)
        except:
            pass
        
        if not jwt_token:
            print("❌ JWT токен не найден в jwt_token.txt")
            return
        
        # Проверяем формат JWT токена
        parts = jwt_token.split('.')
        print(f"JWT токен частей: {len(parts)}")
        print(f"JWT токен: {jwt_token[:50]}...")
        
        if len(parts) != 3:
            print("❌ JWT токен имеет неправильный формат (должно быть 3 части)")
            return
        
        # Читаем account_id и scope из файла
        account_num = None
        scope = None
        
        lines = content.split('\n')
        for i, line in enumerate(lines):
            if line.strip().startswith('num:'):
                account_num = line.split(':', 1)[1].strip()
            elif line.strip().startswith('Scope:'):
                scope = line.split(':', 1)[1].strip()
        
        if not account_num:
            print("❌ Номер счета не найден в jwt_token.txt")
            return
        
        if not scope:
            print("❌ Scope не найден в jwt_token.txt")
            return
        
        # Формируем полный account_id используя scope
        account_id = f"{scope}:{account_num}"
        
        print(f"Account ID: {account_id}")
        print(f"Scope: {scope}")
        
        # Создаем экземпляр для работы с данными счета
        account_data = FinamAccountData()
        
        # Получаем данные счета
        data = account_data.get_account_data(jwt_token, account_id)
        
        if data:
            # Получаем ассеты
            assets = account_data.get_assets(jwt_token)
            
            # Позиции уже включены в данные счета
            positions = data.get('positions', [])
            print(f"✅ Позиций в данных счета: {len(positions)}")
            
            # Получаем заявки
            orders = account_data.get_orders(jwt_token, account_id)
            
            # Сохраняем все данные в файл
            with open('../account_data.txt', 'w', encoding='utf-8') as f:
                f.write(f"ACCOUNT_DATA:\n")
                f.write(json.dumps(data, indent=2, ensure_ascii=False))
                f.write(f"\n\nASSETS:\n")
                if assets:
                    f.write(json.dumps(assets, indent=2, ensure_ascii=False))
                else:
                    f.write("No assets found\n")
                f.write(f"\n\nPOSITIONS:\n")
                if positions:
                    f.write(json.dumps(positions, indent=2, ensure_ascii=False))
                else:
                    f.write("No positions found\n")
                f.write(f"\n\nORDERS:\n")
                if orders:
                    f.write(json.dumps(orders, indent=2, ensure_ascii=False))
                else:
                    f.write("No orders found\n")
            
            print("💾 Данные счета сохранены в account_data.txt")
        
    except Exception as e:
        print(f"❌ Ошибка: {e}")

if __name__ == "__main__":
    main()