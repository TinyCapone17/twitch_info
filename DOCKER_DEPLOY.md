# 🐳 Развертывание с Docker

Самый простой и надежный способ запустить Twitch Stream Analyzer на любом сервере с Docker.

## 🚀 Быстрый старт (5 минут)

### 1. Подготовка сервера

```bash
# Подключение к серверу
ssh your_username@your_server_ip

# Установка Docker и Docker Compose (Ubuntu/Debian)
sudo apt update
sudo apt install docker.io docker-compose -y
sudo systemctl start docker
sudo systemctl enable docker

# Добавление пользователя в группу docker
sudo usermod -aG docker $USER
# Перелогиньтесь или выполните: newgrp docker
```

### 2. Клонирование и настройка

```bash
# Клонирование репозитория
git clone https://github.com/TinyCapone17/twitch_info.git
cd twitch_info

# Настройка конфигурации
cp .env.example .env
nano .env
```

**Настройте .env файл:**
```env
TWITCH_CLIENT_ID=your_client_id_here
TWITCH_CLIENT_SECRET=your_client_secret_here
DATABASE_PATH=/app/data/twitch_streams.db
CHECK_INTERVAL_MINUTES=15
TOP_STREAMERS_COUNT=50
```

### 3. Запуск

```bash
# Запуск контейнера
docker-compose up -d

# Проверка статуса
docker-compose ps
docker-compose logs -f
```

**🎉 Готово!** Приложение работает в фоне и собирает данные.

---

## 📊 Управление приложением

### Основные команды

```bash
# Просмотр статуса
docker-compose ps

# Просмотр логов
docker-compose logs -f twitch-analyzer

# Перезапуск
docker-compose restart

# Остановка
docker-compose stop

# Полная остановка и удаление
docker-compose down
```

### Просмотр собранных данных

```bash
# Подключение к контейнеру
docker-compose exec twitch-analyzer bash

# Внутри контейнера
python stream_analyzer.py
exit
```

### Копирование результатов

```bash
# Копирование базы данных на хост
docker cp twitch_stream_analyzer:/app/data/twitch_streams.db ./

# Копирование результатов анализа
docker cp twitch_stream_analyzer:/app/results/ ./
```

---

## 🔧 Конфигурация для разных сценариев

### Для слабых серверов

Отредактируйте `.env`:
```env
CHECK_INTERVAL_MINUTES=30
TOP_STREAMERS_COUNT=25
```

### Для мощных серверов

```env
CHECK_INTERVAL_MINUTES=5
TOP_STREAMERS_COUNT=100
```

---

## 📈 Автоматический анализ данных

Создайте cron job для автоматического анализа:

```bash
# Редактирование crontab
crontab -e

# Добавить строку для анализа каждое воскресенье в 23:00
0 23 * * 0 cd /path/to/twitch_info && docker-compose exec -T twitch-analyzer python stream_analyzer.py > analysis_$(date +\%Y\%m\%d).log 2>&1
```

---

## 🔄 Обновление приложения

```bash
cd twitch_info

# Получение последних изменений
git pull origin main

# Пересборка и перезапуск
docker-compose down
docker-compose build --no-cache
docker-compose up -d

# Проверка
docker-compose logs -f
```

---

## 📁 Структура данных

После запуска будут созданы директории:
```
twitch_info/
├── data/                 # База данных SQLite
│   └── twitch_streams.db
├── logs/                 # Логи приложения  
│   └── twitch_collector.log
└── results/              # Результаты анализа
    └── stream_analysis.png
```

---

## 🚨 Устранение неполадок

### Контейнер не запускается

```bash
# Проверка логов
docker-compose logs twitch-analyzer

# Проверка образа
docker images | grep twitch

# Пересборка образа
docker-compose build --no-cache
```

### Проблемы с правами доступа

```bash
# Исправление прав на директории данных
sudo chown -R $USER:$USER data/ logs/ results/
chmod 755 data/ logs/ results/
```

### API не работает

```bash
# Тестирование API внутри контейнера
docker-compose exec twitch-analyzer python twitch_collector.py

# Проверка переменных окружения
docker-compose exec twitch-analyzer env | grep TWITCH
```

### Проблемы с базой данных

```bash
# Подключение к базе данных
docker-compose exec twitch-analyzer sqlite3 /app/data/twitch_streams.db

sqlite> .tables
sqlite> SELECT COUNT(*) FROM stream_events;
sqlite> .quit
```

---

## 🔒 Безопасность

### Защита API ключей

```bash
# Установка прав только для владельца на .env
chmod 600 .env

# Проверка, что .env не попал в Git
git status
```

### Обновление системы

```bash
# Регулярно обновляйте Docker
sudo apt update && sudo apt upgrade docker.io docker-compose

# Обновление образов
docker-compose pull
docker-compose up -d
```

---

## 📊 Мониторинг

### Проверка здоровья контейнера

```bash
# Статус здоровья
docker-compose ps

# Детальная информация
docker inspect twitch_stream_analyzer | grep -A 10 Health
```

### Использование ресурсов

```bash
# Статистика использования ресурсов
docker stats twitch_stream_analyzer

# Размер контейнера и образов
docker system df
```

---

## 🌐 Доступ к данным извне

### Настройка обратного прокси (Nginx)

Создайте файл `/etc/nginx/sites-available/twitch-analyzer`:
```nginx
server {
    listen 80;
    server_name your-domain.com;
    
    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### Backup данных

```bash
#!/bin/bash
# backup.sh
DATE=$(date +%Y%m%d_%H%M%S)
docker cp twitch_stream_analyzer:/app/data/twitch_streams.db ./backups/backup_$DATE.db
docker cp twitch_stream_analyzer:/app/logs/ ./backups/logs_$DATE/
```

---

## ✨ Дополнительные возможности

### Запуск только анализатора

```bash
# Разовый анализ данных
docker-compose run --rm twitch-analyzer python stream_analyzer.py
```

### Запуск в режиме отладки

```bash
# Запуск с подключенным терминалом
docker-compose run --rm twitch-analyzer bash
```

### Экспорт данных

```bash
# Экспорт в CSV
docker-compose exec twitch-analyzer sqlite3 -header -csv /app/data/twitch_streams.db "SELECT * FROM stream_events;" > streams_export.csv
```

---

## 🎯 Преимущества Docker развертывания

✅ **Простота**: Один файл конфигурации  
✅ **Переносимость**: Работает на любой системе с Docker  
✅ **Изоляция**: Не конфликтует с другими приложениями  
✅ **Автоматические перезапуски**: При сбоях и перезагрузке сервера  
✅ **Логирование**: Централизованные логи  
✅ **Масштабируемость**: Легко добавить новые сервисы  

---

💡 **Совет**: Для продакшена рекомендуется настроить автоматические backup'ы и мониторинг!