#!/usr/bin/env python3
"""
Финальное исправление файла token.txt
"""

def fix_token_file_final():
    """Исправляет файл token.txt с правильными данными"""
    
    print("🔧 ФИНАЛЬНОЕ ИСПРАВЛЕНИЕ TOKEN.TXT")
    print("=" * 50)
    
    try:
        # Читаем текущий файл
        with open('token.txt', 'r', encoding='utf-8') as f:
            lines = [line.strip() for line in f.readlines() if line.strip()]
        
        print(f"📄 Текущий файл содержит {len(lines)} строк:")
        for i, line in enumerate(lines, 1):
            if i == 1:
                print(f"   {i}. Secret Token: {line[:30]}...")
            elif i == 2:
                print(f"   {i}. Token ID: {line}")
            elif i == 3:
                print(f"   {i}. Account ID (неправильный): {line[:30]}...")
            elif i == 4:
                print(f"   {i}. JWT Token: {line[:30]}...")
        
        # Правильные данные
        secret_token = lines[0] if len(lines) > 0 else ""
        token_id = lines[1] if len(lines) > 1 else ""
        account_id = "385123"  # Правильный номер счёта
        jwt_token = lines[3] if len(lines) > 3 else ""
        
        print(f"\n🔍 Исправленные данные:")
        print(f"   Secret Token: {'✅' if secret_token else '❌'}")
        print(f"   Token ID: {'✅' if token_id else '❌'}")
        print(f"   Account ID: ✅ {account_id}")
        print(f"   JWT Token: {'✅' if jwt_token else '❌'}")
        
        # Создаем правильный порядок
        correct_lines = [
            secret_token,  # Строка 1: Secret Token
            token_id,      # Строка 2: Token ID
            account_id,    # Строка 3: Account ID (исправлен)
            jwt_token      # Строка 4: JWT Token
        ]
        
        # Записываем исправленный файл
        with open('token.txt', 'w', encoding='utf-8') as f:
            for line in correct_lines:
                if line:  # Записываем только непустые строки
                    f.write(line + '\n')
        
        print(f"\n✅ Файл исправлен!")
        print(f"📄 Новый порядок:")
        print(f"   1. Secret Token: {secret_token[:30]}...")
        print(f"   2. Token ID: {token_id}")
        print(f"   3. Account ID: {account_id}")
        print(f"   4. JWT Token: {jwt_token[:30]}...")
        
        return True
        
    except Exception as e:
        print(f"❌ Ошибка исправления файла: {e}")
        return False

if __name__ == "__main__":
    success = fix_token_file_final()
    
    if success:
        print(f"\n🎉 ФАЙЛ ИСПРАВЛЕН! Теперь можно тестировать API")
        print(f"\n💡 ПРАВИЛЬНЫЙ ФОРМАТ:")
        print(f"   URL: https://api.finam.ru/v1/accounts/account_id?account_id=TRQD05:385123")
        print(f"   JWT: Authorization: Bearer <jwt_token>")
    else:
        print(f"\n💥 НЕ УДАЛОСЬ исправить файл")