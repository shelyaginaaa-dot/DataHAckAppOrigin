#!/usr/bin/env python3
"""
Скрипт для догенерации записей с ошибками с новым API ключом
"""

import os
import csv
from pathlib import Path
from tqdm import tqdm
import sys

# Add current directory to PYTHONPATH for src.app.core.llm
sys.path.insert(0, str(Path(__file__).parent))

from src.app.core.llm import call_llm

def load_fixed_prompt():
    """Загружает исправленный промпт"""
    prompt_file = Path("enhanced_prompt_fixed.txt")
    with open(prompt_file, 'r', encoding='utf-8') as f:
        return f.read().strip()

def load_error_questions():
    """Загружает вопросы для записей с ошибками"""
    error_file = Path("data/processed/error_records_to_fix.csv")
    questions = []
    
    with open(error_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f, delimiter=';')
        for row in reader:
            questions.append({
                'uid': row['uid'],
                'question': row['question']
            })
    
    return questions

def generate_api_prediction(prompt: str, question: str) -> str:
    """Генерирует предсказание API через LLM"""
    try:
        response_json = call_llm(
            messages=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": question}
            ],
            temperature=0.1,
            max_tokens=100
        )
        
        if 'choices' in response_json and len(response_json['choices']) > 0:
            prediction = response_json['choices'][0]['message']['content']
        else:
            print(f"⚠️ Неожиданная структура ответа: {response_json}")
            return "GET /v1/error"

        # Очистка и форматирование
        prediction = prediction.strip().strip('"').strip("'")
        
        # Проверка формата
        if not prediction.startswith(('GET ', 'POST ', 'DELETE ')):
            if '/v1/' in prediction:
                if 'GET' in prediction.upper():
                    prediction = f"GET /v1/{prediction.split('/v1/')[1]}"
                elif 'POST' in prediction.upper():
                    prediction = f"POST /v1/{prediction.split('/v1/')[1]}"
                else:
                    prediction = f"GET /v1/{prediction.split('/v1/')[1]}"
        
        return prediction
        
    except Exception as e:
        print(f"❌ Ошибка вызова LLM: {e}")
        return "GET /v1/error"

def parse_prediction(prediction: str):
    """Парсит предсказание на тип и запрос"""
    parts = prediction.split(' ', 1)
    if len(parts) == 2:
        return parts[0], parts[1]
    else:
        return "GET", "/v1/error"

def main():
    print("🔧 ДОГЕНЕРАЦИЯ ЗАПИСЕЙ С ОШИБКАМИ")
    print("=" * 50)
    
    # Загрузка промпта
    print("📝 Загрузка исправленного промпта...")
    prompt = load_fixed_prompt()
    print(f"✅ Промпт загружен ({len(prompt)} символов)")
    
    # Загрузка вопросов с ошибками
    print("📊 Загрузка записей с ошибками...")
    error_questions = load_error_questions()
    print(f"✅ Загружено {len(error_questions)} записей для исправления")
    
    # Проверка настроек
    api_key = os.getenv('OPENROUTER_API_KEY')
    model = os.getenv('OPENROUTER_MODEL', 'openai/gpt-4o-mini')
    
    print(f"\n🔧 Настройки:")
    print(f"   Модель: {model}")
    print(f"   API Key: {'✅ Установлен' if api_key else '❌ Не установлен'}")
    
    if not api_key:
        print("❌ ОШИБКА: Установите переменную OPENROUTER_API_KEY")
        return
    
    # Генерация исправлений
    print(f"\n🤖 Генерация исправлений через {model}...")
    
    fixed_records = []
    
    for i, record in enumerate(tqdm(error_questions, desc="Исправление")):
        uid = record['uid']
        question = record['question']
        
        # Генерация предсказания
        prediction = generate_api_prediction(prompt, question)
        pred_type, pred_request = parse_prediction(prediction)
        
        fixed_records.append({
            'uid': uid,
            'type': pred_type,
            'request': pred_request
        })
        
        # Показать примеры каждые 25 записей
        if (i + 1) % 25 == 0:
            print(f"\n[{i+1}/{len(error_questions)}] Последний пример:")
            print(f"   Q: {question}")
            print(f"   A: {prediction}")
    
    # Сохранение результатов
    output_file = Path("data/processed/error_fixes.csv")
    print(f"\n💾 Сохранение исправлений в {output_file}...")
    
    with open(output_file, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['uid', 'type', 'request'], delimiter=';')
        writer.writeheader()
        writer.writerows(fixed_records)
    
    print(f"✅ Исправления сохранены: {output_file}")
    
    # Статистика
    type_counts = {}
    for record in fixed_records:
        type_counts[record['type']] = type_counts.get(record['type'], 0) + 1
    
    print(f"\n📈 Статистика исправлений:")
    print(f"   Всего исправлений: {len(fixed_records)}")
    for req_type, count in type_counts.items():
        percentage = (count / len(fixed_records)) * 100
        print(f"   {req_type}: {count} ({percentage:.1f}%)")
    
    # Примеры
    print(f"\n🔍 Примеры исправлений:")
    for i, record in enumerate(fixed_records[:5]):
        question = error_questions[i]['question']
        print(f"   Q: {question}")
        print(f"   A: {record['type']} {record['request']}")
        print()
    
    print(f"🎯 Готово! Файл исправлений: {output_file}")

if __name__ == "__main__":
    main()