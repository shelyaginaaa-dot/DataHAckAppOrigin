import csv
from pathlib import Path

def merge_fixes():
    # Файлы
    original_file = Path("data/processed/submission_fixed_llm.csv")
    fixes_file = Path("data/processed/error_fixes.csv")
    output_file = Path("data/processed/submission_final_fixed.csv")
    
    print("Объединение исправлений с основным файлом...")
    
    # 1. Загрузить исправления
    fixes = {}
    with open(fixes_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f, delimiter=';')
        for row in reader:
            fixes[row['uid']] = {
                'type': row['type'],
                'request': row['request']
            }
    
    print(f"Загружено {len(fixes)} исправлений")
    
    # 2. Обновить основной файл
    updated_records = []
    fixes_applied = 0
    
    with open(original_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f, delimiter=';')
        for row in reader:
            uid = row['uid']
            
            if uid in fixes:
                # Применить исправление
                updated_records.append({
                    'uid': uid,
                    'type': fixes[uid]['type'],
                    'request': fixes[uid]['request']
                })
                fixes_applied += 1
            else:
                # Оставить как есть
                updated_records.append({
                    'uid': uid,
                    'type': row['type'],
                    'request': row['request']
                })
    
    # 3. Сохранить результат
    with open(output_file, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['uid', 'type', 'request'], delimiter=';')
        writer.writeheader()
        writer.writerows(updated_records)
    
    print(f"Применено {fixes_applied} исправлений")
    print(f"Итоговый файл: {output_file}")
    print(f"Всего записей: {len(updated_records)}")
    
    # 4. Статистика
    type_counts = {}
    error_count = 0
    for record in updated_records:
        type_counts[record['type']] = type_counts.get(record['type'], 0) + 1
        if record['request'] == '/v1/error':
            error_count += 1
    
    print(f"\nСтатистика итогового файла:")
    for req_type, count in type_counts.items():
        percentage = (count / len(updated_records)) * 100
        print(f"   {req_type}: {count} ({percentage:.1f}%)")
    
    print(f"\nОшибок осталось: {error_count}")
    
    return output_file

if __name__ == "__main__":
    merge_fixes()