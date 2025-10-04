#!/usr/bin/env python3
"""
Скрипт для обновления JWT токена в pass_.py используя Secret Token из token.txt
"""

import requests
import re

def update_jwt_from_token_file():
    """Обновляет JWT токен в pass_.py используя Secret Token из token.txt"""
    
    try:
        # Читаем Secret Token из token.txt
        with open('token.txt', 'r', encoding='utf-8') as f:
            lines = [line.strip() for line in f.readlines() if line.strip()]
            
        # Ищем Secret Token (JWT токен) - обычно самая длинная строка
        secret_token = None
        for line in lines:
            if line.startswith('eyJ') and len(line) > 1000:  # JWT токены обычно очень длинные
                secret_token = line
                break
        
        if not secret_token:
            print('❌ Secret Token не найден в token.txt')
            return False
        
        print('🔄 Получение нового JWT токена...')
        print(f'Secret Token: {secret_token[:50]}...')
        
        headers = {
            'Authorization': secret_token,
            'Accept': 'application/json'
        }
        
        response = requests.post('https://api.finam.ru/v1/sessions', headers=headers, timeout=30)
        print(f'Статус: {response.status_code}')
        
        if response.status_code == 200:
            jwt_token = response.text.strip('"')
            print(f'✅ Новый JWT получен (длина: {len(jwt_token)})')
            print(f'JWT: {jwt_token[:50]}...')
            
            # Обновляем pass_.py
            with open('pass_.py', 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Заменяем JWT токен
            pattern = r'FINAM_ACCESS_TOKEN = "eyJ[^"]*"'
            new_token_line = f'FINAM_ACCESS_TOKEN = "{jwt_token}"'
            
            if re.search(pattern, content):
                content = re.sub(pattern, new_token_line, content)
                
                with open('pass_.py', 'w', encoding='utf-8') as f:
                    f.write(content)
                
                print('✅ pass_.py обновлен с новым JWT токеном')
                
                # Тестируем новый токен
                print('🧪 Тестирование нового токена...')
                test_headers = {
                    'Authorization': jwt_token,
                    'Accept': 'application/json'
                }
                
                test_response = requests.get(
                    'https://api.finam.ru/v1/accounts/account_id', 
                    headers=test_headers, 
                    params={'account_id': 'TRQD05:385123'},
                    timeout=30
                )
                
                print(f'Тест API: {test_response.status_code}')
                if test_response.status_code == 200:
                    print('🎉 Новый JWT токен работает!')
                    return True
                else:
                    print(f'❌ Ошибка теста: {test_response.text}')
                    return False
                    
            else:
                print('❌ Не найден FINAM_ACCESS_TOKEN в pass_.py')
                return False
                
        else:
            print(f'❌ Ошибка получения JWT: {response.text}')
            return False
            
    except Exception as e:
        print(f'❌ Ошибка: {e}')
        return False

if __name__ == "__main__":
    success = update_jwt_from_token_file()
    if success:
        print('\n🚀 Готово! Теперь можно запускать GUI')
    else:
        print('\n❌ Не удалось обновить JWT токен')