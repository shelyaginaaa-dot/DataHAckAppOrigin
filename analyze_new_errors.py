import csv

def analyze_errors():
    # Загружаем наш новый файл
    new_file = 'data/processed/submission_final_fixed.csv'
    original_answers = 'data/processed/test_with_our_answers.csv'

    print('Анализ ошибок в новом submission файле...')

    # Загружаем правильные ответы
    correct_answers = {}
    with open(original_answers, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f, delimiter=';')
        for row in reader:
            correct_answers[row['uid']] = {
                'question': row['question'],
                'correct_type': row['predicted_type'],
                'correct_request': row['predicted_request'],
                'full_answer': row['full_answer']
            }

    # Загружаем наши новые ответы
    our_answers = {}
    with open(new_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f, delimiter=';')
        for row in reader:
            our_answers[row['uid']] = {
                'our_type': row['type'],
                'our_request': row['request']
            }

    # Сравниваем и находим ошибки
    errors = []
    correct_count = 0

    for uid in correct_answers:
        if uid in our_answers:
            correct = correct_answers[uid]
            ours = our_answers[uid]
            
            # Сравниваем полный ответ
            correct_full = correct['full_answer']
            our_full = f"{ours['our_type']} {ours['our_request']}"
            
            if correct_full != our_full:
                errors.append({
                    'uid': uid,
                    'question': correct['question'],
                    'correct': correct_full,
                    'our': our_full,
                    'error_type': 'mismatch'
                })
            else:
                correct_count += 1

    print(f'Правильных ответов: {correct_count}/{len(correct_answers)} ({correct_count/len(correct_answers)*100:.1f}%)')
    print(f'Ошибок найдено: {len(errors)}')

    # Показываем первые 15 ошибок
    print('\nПервые 15 ошибок:')
    for i, error in enumerate(errors[:15]):
        print(f'[{i+1}] {error["uid"]}')
        print(f'   Q: {error["question"]}')
        print(f'   Правильно: {error["correct"]}')
        print(f'   Наш ответ: {error["our"]}')
        print()

    # Анализ типов ошибок
    print('Анализ паттернов ошибок:')
    
    # Ошибки в HTTP методах
    method_errors = 0
    endpoint_errors = 0
    parameter_errors = 0
    
    for error in errors:
        correct_parts = error['correct'].split(' ', 1)
        our_parts = error['our'].split(' ', 1)
        
        if len(correct_parts) >= 2 and len(our_parts) >= 2:
            if correct_parts[0] != our_parts[0]:
                method_errors += 1
            elif correct_parts[1] != our_parts[1]:
                endpoint_errors += 1
    
    print(f'Ошибки в HTTP методах: {method_errors}')
    print(f'Ошибки в эндпоинтах: {endpoint_errors}')
    
    return errors

if __name__ == "__main__":
    analyze_errors()