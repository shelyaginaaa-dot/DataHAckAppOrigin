#!/usr/bin/env python3
"""
Менеджер токенов - автоматическое обновление JWT токена
"""

import threading
import time
import logging
from pathlib import Path
import sys
import os

# Добавляем путь к finam_api
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'finam_api'))

from auth import FinamAuth

logger = logging.getLogger(__name__)

class TokenManager:
    """Менеджер автоматического обновления токенов"""
    
    def __init__(self, update_interval: int = 300):  # 5 минут = 300 секунд
        """
        Инициализация менеджера токенов
        
        Args:
            update_interval: Интервал обновления в секундах (по умолчанию 5 минут)
        """
        self.update_interval = update_interval
        self.auth = FinamAuth()
        self.running = False
        self.update_thread = None
        
        # Пути к файлам
        self.token_file = Path(__file__).parent / 'token.txt'
        self.jwt_file = Path(__file__).parent / 'jwt_token.txt'
        
        logger.info(f"🔧 TokenManager инициализирован (обновление каждые {update_interval//60} минут)")
    
    def get_secret_token(self) -> str:
        """Получить Secret Token из файла"""
        try:
            with open(self.token_file, 'r', encoding='utf-8') as f:
                secret_token = f.readline().strip()
            
            if not secret_token:
                raise ValueError("Secret Token пуст")
                
            return secret_token
            
        except Exception as e:
            logger.error(f"❌ Ошибка чтения Secret Token: {e}")
            raise
    
    def update_jwt_token(self) -> bool:
        """Обновить JWT токен"""
        try:
            logger.info("🔄 Обновление JWT токена...")
            
            # Получаем Secret Token
            secret_token = self.get_secret_token()
            
            # Получаем новый JWT токен
            jwt_token = self.auth.get_jwt_token(secret_token)
            
            if not jwt_token:
                logger.error("❌ Не удалось получить JWT токен")
                return False
            
            # Обновляем файл jwt_token.txt
            self._save_jwt_token(jwt_token)
            
            logger.info("✅ JWT токен успешно обновлен")
            return True
            
        except Exception as e:
            logger.error(f"❌ Ошибка обновления JWT токена: {e}")
            return False
    
    def _save_jwt_token(self, jwt_token: str):
        """Сохранить JWT токен в файл"""
        try:
            # Читаем существующий файл
            if self.jwt_file.exists():
                with open(self.jwt_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Заменяем токен в JSON блоке
                import re
                pattern = r'\{\s*\n\s*"token":\s*"[^"]*"\s*\n\s*\}'
                replacement = '{\n "token": "' + jwt_token + '"\n}'
                new_content = re.sub(pattern, replacement, content, count=1)
                
                # Сохраняем обновленный файл
                with open(self.jwt_file, 'w', encoding='utf-8') as f:
                    f.write(new_content)
            else:
                # Создаем новый файл
                content = f"""JWT_TOKEN:
{{
 "token": "{jwt_token}"
}}
num: 385123
Scope: TRQD05"""
                
                with open(self.jwt_file, 'w', encoding='utf-8') as f:
                    f.write(content)
            
            logger.info("💾 JWT токен сохранен в jwt_token.txt")
            
        except Exception as e:
            logger.error(f"❌ Ошибка сохранения JWT токена: {e}")
            raise
    
    def start_auto_update(self):
        """Запустить автоматическое обновление токена"""
        if self.running:
            logger.warning("⚠️ Автообновление уже запущено")
            return
        
        logger.info("🚀 Запуск автоматического обновления токена")
        
        # Сначала обновляем токен сразу
        self.update_jwt_token()
        
        # Запускаем фоновый поток
        self.running = True
        self.update_thread = threading.Thread(target=self._update_loop, daemon=True)
        self.update_thread.start()
        
        logger.info(f"✅ Автообновление запущено (каждые {self.update_interval//60} минут)")
    
    def stop_auto_update(self):
        """Остановить автоматическое обновление токена"""
        if not self.running:
            return
        
        logger.info("🛑 Остановка автоматического обновления токена")
        self.running = False
        
        if self.update_thread and self.update_thread.is_alive():
            self.update_thread.join(timeout=5)
        
        logger.info("✅ Автообновление остановлено")
    
    def _update_loop(self):
        """Основной цикл обновления токена"""
        while self.running:
            try:
                # Ждем интервал обновления
                for _ in range(self.update_interval):
                    if not self.running:
                        break
                    time.sleep(1)
                
                if self.running:
                    # Обновляем токен
                    success = self.update_jwt_token()
                    
                    if not success:
                        logger.error("❌ Не удалось обновить токен, повторная попытка через 1 минуту")
                        time.sleep(60)  # Ждем минуту перед повторной попыткой
                        
            except Exception as e:
                logger.error(f"❌ Ошибка в цикле обновления: {e}")
                time.sleep(60)  # Ждем минуту перед повторной попыткой

# Глобальный экземпляр менеджера токенов
_token_manager = None

def get_token_manager() -> TokenManager:
    """Получить глобальный экземпляр менеджера токенов"""
    global _token_manager
    if _token_manager is None:
        _token_manager = TokenManager()
    return _token_manager

def start_token_auto_update():
    """Запустить автоматическое обновление токена"""
    manager = get_token_manager()
    manager.start_auto_update()

def stop_token_auto_update():
    """Остановить автоматическое обновление токена"""
    manager = get_token_manager()
    manager.stop_auto_update()

if __name__ == "__main__":
    # Тест менеджера токенов
    logging.basicConfig(level=logging.INFO)
    
    manager = TokenManager(update_interval=30)  # Тест каждые 30 секунд
    
    try:
        manager.start_auto_update()
        
        # Ждем несколько циклов
        time.sleep(90)
        
    except KeyboardInterrupt:
        print("\n🛑 Остановка по Ctrl+C")
    finally:
        manager.stop_auto_update()