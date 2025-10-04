#!/usr/bin/env python3
"""
Скрипт для получения списка счетов
"""

import requests

def get_accounts():
    """Получает список счетов"""
    
    # Читаем Secret Token из token.txt
    with open('token.txt', 'r', encoding='utf-8') as f:
        lines = [line.strip() for line in f.readlines() if line.strip()]

    secret_token = lines[0]

    print('🔍 Получение списка счетов...')
    headers = {
        'Authorization': secret_token,
        'Accept': 'application/json'
    }

    # Получаем список счетов
    response = requests.get('https://api.finam.ru/v1/accounts', headers=headers, timeout=30)

    print(f'Статус: {response.status_code}')
    if response.status_code == 200:
        accounts = response.json()
        print('✅ Список счетов получен:')
        for account in accounts.get('accounts', []):
            print(f'   Account ID: {account.get("account_id")}')
            print(f'   Тип: {account.get("type")}')
            print(f'   Статус: {account.get("status")}')
            print('---')
        return accounts
    else:
        print(f'❌ Ошибка: {response.text}')
        return None

if __name__ == "__main__":
    get_accounts()