#!/usr/bin/env python3
"""
Скрипт для извлечения записей с ошибками из submission файла
и создания отдельного файла для догенерации
"""

import csv
from pathlib import Path

def extract_error_records():
    """Извлекает записи с /v1/error и создает файл для догенерации"""
    
    # Пути к файлам
    submission_file = Path("data/processed/submission_fixed_llm.csv")
    test_file = Path("data/processed/test.csv")
    error_records_file = Path("data/processed/error_records_to_fix.csv")
    
    print("🔍 Извлечение записей с ошибками...")
    
    # 1. Найти все uid с ошибками
    error_uids = []
    with open(submission_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f, delimiter=';')
        for row in reader:
            if row['request'] == '/v1/error':
                error_uids.append(row['uid'])
    
    print(f"✅ Найдено {len(error_uids)} записей с ошибками")
    
    # 2. Найти соответствующие вопросы в test.csv
    error_questions = []
    with open(test_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f, delimiter=';')
        for row in reader:
            if row['uid'] in error_uids:
                error_questions.append({
                    'uid': row['uid'],
                    'question': row['question']
                })
    
    print(f"✅ Найдено {len(error_questions)} соответствующих вопросов")
    
    # 3. Сохранить в отдельный файл
    with open(error_records_file, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['uid', 'question'], delimiter=';')
        writer.writeheader()
        writer.writerows(error_questions)
    
    print(f"💾 Сохранено в: {error_records_file}")
    
    # 4. Показать примеры
    print("\n🔍 Примеры записей для догенерации:")
    for i, record in enumerate(error_questions[:5]):
        print(f"   [{i+1}] {record['uid']}: {record['question']}")
    
    return error_records_file

if __name__ == "__main__":
    extract_error_records()