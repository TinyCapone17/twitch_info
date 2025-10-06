#!/usr/bin/env python3
"""
Twitch Stream Data Scheduler
Автоматически запускает сбор данных через заданные интервалы
"""

import schedule
import time
import subprocess
import sys
from datetime import datetime
import os
from dotenv import load_dotenv

load_dotenv()

def run_collector():
    """Запускает сборщик данных"""
    try:
        print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Запуск сбора данных...")
        
        # Запускаем скрипт сборщика
        result = subprocess.run([
            sys.executable, 'twitch_collector.py'
        ], capture_output=True, text=True, cwd=os.path.dirname(os.path.abspath(__file__)))
        
        if result.returncode == 0:
            print("✓ Сбор данных успешно завершен")
            if result.stdout:
                print("Вывод:")
                print(result.stdout)
        else:
            print("✗ Ошибка при сборе данных")
            if result.stderr:
                print("Ошибки:")
                print(result.stderr)
                
    except Exception as e:
        print(f"✗ Исключение при запуске сборщика: {e}")

def main():
    """Основная функция планировщика"""
    interval = int(os.getenv('CHECK_INTERVAL_MINUTES', 15))
    
    print(f"Планировщик сбора данных Twitch запущен")
    print(f"Интервал сбора: каждые {interval} минут")
    print("Для остановки нажмите Ctrl+C")
    
    # Планируем регулярный сбор данных
    schedule.every(interval).minutes.do(run_collector)
    
    # Запускаем сразу при старте
    run_collector()
    
    try:
        while True:
            schedule.run_pending()
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nПланировщик остановлен")

if __name__ == '__main__':
    main()