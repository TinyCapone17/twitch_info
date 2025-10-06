# Используем официальный Python образ
FROM python:3.11-slim

# Устанавливаем системные зависимости
RUN apt-get update && apt-get install -y \
    sqlite3 \
    && rm -rf /var/lib/apt/lists/*

# Создаем рабочую директорию
WORKDIR /app

# Копируем файлы зависимостей
COPY requirements.txt .

# Устанавливаем Python зависимости
RUN pip install --no-cache-dir -r requirements.txt

# Копируем исходный код
COPY *.py ./
COPY *.md ./

# Создаем директории для данных и логов
RUN mkdir -p /app/data /app/logs

# Устанавливаем переменные окружения
ENV DATABASE_PATH=/app/data/twitch_streams.db
ENV PYTHONUNBUFFERED=1

# Создаем пользователя для безопасности (не root)
RUN useradd --create-home --shell /bin/bash app && chown -R app:app /app
USER app

# Открываем порт (если понадобится веб-интерфейс в будущем)
EXPOSE 8000

# Команда по умолчанию - запуск планировщика
CMD ["python", "scheduler.py"]