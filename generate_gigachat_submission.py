#!/usr/bin/env python3
"""
Генерация submission файла через GigaChat API с улучшенным промптом
"""

import os
import csv
import json
import uuid
import requests
import logging
from pathlib import Path
from tqdm import tqdm
import sys
import time

# Настройка логирования
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Конфигурация GigaChat
GIGACHAT_CONFIG = {
    "auth_key": "Y2YwMjA4YmItZTQyYy00ZDBmLTk0NWQtYzUwYzNiZWFhNmUyOmRkZTZjYTc1LWMzNDktNGVlMi05NWFhLWQ3MTEzYTc3NWJlNQ==",
    "client_id": "cf0208bb-e42c-4d0f-945d-c50c3beaa6e2",
    "client_secret": "dde6ca75-c349-4ee2-95aa-d7113a775be5",
    "model": "GigaChat",
    "temperature": 0.0,  # Максимальная детерминированность для API запросов
    "top_p": 0.1,        # Минимальная случайность
    "max_tokens": 150,   # Короткие ответы для API запросов
    "repetition_penalty": 1.0,
    "stream": False,
    "base_url": "https://gigachat.devices.sberbank.ru/api/v1",
    "auth_url": "https://ngw.devices.sberbank.ru:9443/api/v2/oauth",
    "scope": "GIGACHAT_API_PERS",
    "max_retries": 3,
    "timeout": 60
}

class GigaChatClient:
    """Клиент для работы с GigaChat API"""
    
    def __init__(self):
        self.config = GIGACHAT_CONFIG
        self._token = None
        self._token_expires_at = 0
    
    def _get_token(self) -> str:
        """Получение токена доступа для GigaChat"""
        current_time = time.time()
        
        # Если токен еще действителен, используем его
        if self._token and current_time < self._token_expires_at:
            return self._token
        
        try:
            logger.info("🔑 Получение нового токена GigaChat...")
            
            headers = {
                'Content-Type': 'application/x-www-form-urlencoded',
                'Accept': 'application/json',
                'RqUID': str(uuid.uuid4()),
                'Authorization': f'Basic {self.config["auth_key"]}'
            }
            
            payload = {
                'scope': self.config["scope"]
            }
            
            response = requests.post(
                self.config["auth_url"],
                headers=headers,
                data=payload,
                timeout=30,
                verify=False
            )
            
            response.raise_for_status()
            token_data = response.json()
            
            self._token = token_data['access_token']
            # Токен действует 30 минут, обновляем за 5 минут до истечения
            self._token_expires_at = current_time + (token_data.get('expires_in', 1800) - 300)
            
            logger.info("✅ Токен GigaChat получен успешно")
            return self._token
            
        except Exception as e:
            logger.error(f"❌ Ошибка получения токена GigaChat: {e}")
            raise
    
    def call_gigachat(self, messages: list) -> str:
        """Вызов GigaChat API"""
        for attempt in range(self.config["max_retries"]):
            try:
                token = self._get_token()
                
                headers = {
                    'Content-Type': 'application/json',
                    'Accept': 'application/json',
                    'Authorization': f'Bearer {token}',
                    'X-Client-ID': self.config["client_id"],
                    'X-Request-ID': str(uuid.uuid4()),
                    'X-Session-ID': str(uuid.uuid4())
                }
                
                payload = {
                    "model": self.config["model"],
                    "messages": messages,
                    "temperature": self.config["temperature"],
                    "top_p": self.config["top_p"],
                    "n": 1,
                    "stream": self.config["stream"],
                    "max_tokens": self.config["max_tokens"],
                    "repetition_penalty": self.config["repetition_penalty"]
                }
                
                response = requests.post(
                    f"{self.config['base_url']}/chat/completions",
                    headers=headers,
                    json=payload,
                    timeout=self.config["timeout"],
                    verify=False
                )
                
                response.raise_for_status()
                result = response.json()
                
                if 'choices' in result and len(result['choices']) > 0:
                    return result['choices'][0]['message']['content'].strip()
                else:
                    logger.error(f"❌ Неожиданный формат ответа: {result}")
                    return "GET /v1/error"
            
            except requests.exceptions.RequestException as e:
                logger.warning(f"⚠️ Попытка {attempt + 1}/{self.config['max_retries']} неудачна: {e}")
                if attempt < self.config["max_retries"] - 1:
                    time.sleep(2 ** attempt)  # Exponential backoff
                else:
                    logger.error(f"❌ Все попытки исчерпаны: {e}")
                    return "GET /v1/error"
            
            except Exception as e:
                logger.error(f"❌ Неожиданная ошибка GigaChat: {e}")
                return "GET /v1/error"

def load_improved_prompt() -> str:
    """Загружает промпт для сдачи из finam-x-hse-trade-ai-hack-trader/"""
    prompt_file = Path("finam-x-hse-trade-ai-hack-trader/PROMPT_FOR_SUBMISSION.txt")
    if not prompt_file.exists():
        raise FileNotFoundError(f"Файл промпта не найден: {prompt_file}")
    
    with open(prompt_file, 'r', encoding='utf-8') as f:
        return f.read().strip()

def load_test_questions() -> list:
    """Загружает тестовые вопросы"""
    test_file = Path("data/processed/test.csv")
    if not test_file.exists():
        raise FileNotFoundError(f"Файл тестовых данных не найден: {test_file}")
    
    questions = []
    with open(test_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f, delimiter=';')
        for row in reader:
            questions.append({
                'uid': row['uid'],
                'question': row['question']
            })
    
    return questions

def generate_api_prediction(client: GigaChatClient, prompt: str, question: str) -> str:
    """Генерирует предсказание API через GigaChat"""
    try:
        messages = [
            {"role": "system", "content": prompt},
            {"role": "user", "content": question}
        ]
        
        prediction = client.call_gigachat(messages)
        
        # Очистка и форматирование
        prediction = prediction.strip().strip('"').strip("'")
        
        # Проверка формата
        if not prediction.startswith(('GET ', 'POST ', 'DELETE ')):
            if '/v1/' in prediction:
                if 'GET' in prediction.upper():
                    prediction = f"GET /v1/{prediction.split('/v1/')[1]}"
                elif 'POST' in prediction.upper():
                    prediction = f"POST /v1/{prediction.split('/v1/')[1]}"
                elif 'DELETE' in prediction.upper():
                    prediction = f"DELETE /v1/{prediction.split('/v1/')[1]}"
                else:
                    prediction = f"GET /v1/{prediction.split('/v1/')[1]}"
        
        return prediction
        
    except Exception as e:
        logger.error(f"❌ Ошибка генерации предсказания: {e}")
        return "GET /v1/error"

def parse_prediction(prediction: str) -> tuple:
    """Парсит предсказание на тип и запрос"""
    parts = prediction.split(' ', 1)
    if len(parts) == 2:
        return parts[0], parts[1]
    else:
        return "GET", "/v1/error"

def main():
    print("🚀 ГЕНЕРАЦИЯ SUBMISSION ЧЕРЕЗ GIGACHAT")
    print("=" * 60)
    
    try:
        # Инициализация клиента
        print("🤖 Инициализация GigaChat клиента...")
        client = GigaChatClient()
        
        # Загрузка улучшенного промпта
        print("📝 Загрузка улучшенного промпта...")
        prompt = load_improved_prompt()
        print(f"✅ Промпт загружен ({len(prompt)} символов)")
        
        # Загрузка тестовых данных
        print("📊 Загрузка тестовых данных...")
        test_questions = load_test_questions()
        print(f"✅ Загружено {len(test_questions)} вопросов")
        
        # Тест подключения
        print("🔧 Тестирование подключения к GigaChat...")
        test_prediction = generate_api_prediction(
            client, 
            prompt, 
            "Актуальная цена Сбербанка"
        )
        print(f"✅ Тест успешен: {test_prediction}")
        
        # Генерация предсказаний
        print(f"\n🤖 Генерация предсказаний через GigaChat...")
        print(f"📊 Модель: {GIGACHAT_CONFIG['model']}")
        print(f"🌡️ Temperature: {GIGACHAT_CONFIG['temperature']}")
        print(f"🎯 Top-p: {GIGACHAT_CONFIG['top_p']}")
        
        results = []
        
        for i, question_data in enumerate(tqdm(test_questions, desc="Генерация")):
            uid = question_data['uid']
            question = question_data['question']
            
            # Генерация предсказания
            prediction = generate_api_prediction(client, prompt, question)
            pred_type, pred_request = parse_prediction(prediction)
            
            results.append({
                'uid': uid,
                'type': pred_type,
                'request': pred_request
            })
            
            # Показать примеры каждые 50 записей
            if (i + 1) % 50 == 0:
                print(f"\n[{i+1}/{len(test_questions)}] Последний пример:")
                print(f"   Q: {question}")
                print(f"   A: {prediction}")
        
        # Сохранение результатов
        output_file = Path("data/processed/submission_gigachat_v2.csv")
        print(f"\n💾 Сохранение в {output_file}...")
        
        with open(output_file, 'w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=['uid', 'type', 'request'], delimiter=';')
            writer.writeheader()
            writer.writerows(results)
        
        print(f"✅ Submission сохранен: {output_file}")
        
        # Статистика
        type_counts = {}
        error_count = 0
        for result in results:
            type_counts[result['type']] = type_counts.get(result['type'], 0) + 1
            if result['request'] == '/v1/error':
                error_count += 1
        
        print(f"\n📈 Статистика:")
        print(f"   Всего предсказаний: {len(results)}")
        for req_type, count in type_counts.items():
            percentage = (count / len(results)) * 100
            print(f"   {req_type}: {count} ({percentage:.1f}%)")
        
        print(f"\n❌ Ошибок: {error_count}")
        
        # Примеры
        print(f"\n🔍 Примеры предсказаний:")
        for i, result in enumerate(results[:5]):
            question = test_questions[i]['question']
            print(f"   Q: {question}")
            print(f"   A: {result['type']} {result['request']}")
            print()
        
        print(f"🎯 Готово! Файл: {output_file}")
        
    except Exception as e:
        logger.error(f"❌ Критическая ошибка: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())