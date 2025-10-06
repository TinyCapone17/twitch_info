# 🖥️ Развертывание на сервере

Инструкция для запуска Twitch Stream Analyzer на сервере для непрерывного сбора данных.

## 📋 Требования к серверу

- **OS**: Ubuntu 20.04+ / CentOS 8+ / Debian 11+
- **Python**: 3.8+
- **RAM**: минимум 512MB
- **Дисковое пространство**: минимум 1GB свободного места
- **Интернет**: стабильное подключение

## 🚀 Пошаговое развертывание

### 1. Подключение к серверу

```bash
ssh your_username@your_server_ip
```

### 2. Обновление системы и установка Python

```bash
# Ubuntu/Debian
sudo apt update && sudo apt upgrade -y
sudo apt install python3 python3-pip git sqlite3 -y

# CentOS/RHEL
sudo yum update -y
sudo yum install python3 python3-pip git sqlite -y
```

### 3. Создание пользователя для приложения (рекомендуется)

```bash
# Создание пользователя
sudo useradd -m -s /bin/bash twitch-analyzer
sudo su - twitch-analyzer
```

### 4. Клонирование репозитория

```bash
git clone https://github.com/TinyCapone17/twitch_info.git
cd twitch_info
```

### 5. Установка Python зависимостей

```bash
# Создание виртуального окружения (рекомендуется)
python3 -m venv venv
source venv/bin/activate

# Установка зависимостей
pip install -r requirements.txt
```

### 6. Настройка конфигурации

```bash
# Копирование примера конфигурации
cp .env.example .env

# Редактирование конфигурации
nano .env
```

Вставьте ваши Twitch API ключи:
```env
TWITCH_CLIENT_ID=your_client_id_here
TWITCH_CLIENT_SECRET=your_client_secret_here
DATABASE_PATH=twitch_streams.db
CHECK_INTERVAL_MINUTES=15
TOP_STREAMERS_COUNT=50
```

### 7. Тестовый запуск

```bash
# Активируйте виртуальное окружение если не активировано
source venv/bin/activate

# Тестовый сбор данных
python3 twitch_collector.py
```

### 8. Настройка автозапуска через systemd

Создайте systemd service файл:

```bash
sudo nano /etc/systemd/system/twitch-analyzer.service
```

Содержимое файла:
```ini
[Unit]
Description=Twitch Stream Analyzer
After=network.target

[Service]
Type=simple
User=twitch-analyzer
WorkingDirectory=/home/twitch-analyzer/twitch_info
Environment=PATH=/home/twitch-analyzer/twitch_info/venv/bin
ExecStart=/home/twitch-analyzer/twitch_info/venv/bin/python scheduler.py
Restart=always
RestartSec=10

# Логирование
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

### 9. Запуск и включение автозапуска

```bash
# Перезагрузка конфигурации systemd
sudo systemctl daemon-reload

# Включение автозапуска
sudo systemctl enable twitch-analyzer.service

# Запуск сервиса
sudo systemctl start twitch-analyzer.service

# Проверка статуса
sudo systemctl status twitch-analyzer.service
```

## 📊 Управление сервисом

### Основные команды

```bash
# Просмотр статуса
sudo systemctl status twitch-analyzer.service

# Остановка
sudo systemctl stop twitch-analyzer.service

# Перезапуск
sudo systemctl restart twitch-analyzer.service

# Просмотр логов
sudo journalctl -u twitch-analyzer.service -f

# Просмотр последних логов
sudo journalctl -u twitch-analyzer.service --since "1 hour ago"
```

### Просмотр логов приложения

```bash
cd /home/twitch-analyzer/twitch_info
tail -f twitch_collector.log
```

## 🔧 Настройка firewall (если нужно)

```bash
# Ubuntu (ufw)
sudo ufw allow ssh
sudo ufw enable

# CentOS (firewalld)
sudo firewall-cmd --permanent --add-service=ssh
sudo firewall-cmd --reload
```

## 📈 Мониторинг и анализ данных

### Удаленный доступ к данным

```bash
# Подключение к серверу
ssh twitch-analyzer@your_server_ip

# Переход в директорию проекта
cd twitch_info
source venv/bin/activate

# Запуск анализа
python3 stream_analyzer.py
```

### Копирование результатов на локальный компьютер

```bash
# С вашего локального компьютера
scp twitch-analyzer@your_server_ip:/home/twitch-analyzer/twitch_info/stream_analysis.png ./
scp twitch-analyzer@your_server_ip:/home/twitch-analyzer/twitch_info/twitch_streams.db ./
```

## 🔄 Автоматическое обновление кода

Создайте скрипт для обновления:

```bash
nano /home/twitch-analyzer/update_app.sh
```

Содержимое:
```bash
#!/bin/bash
cd /home/twitch-analyzer/twitch_info
git pull origin main
source venv/bin/activate
pip install -r requirements.txt
sudo systemctl restart twitch-analyzer.service
echo "Application updated and restarted"
```

Сделайте скрипт исполняемым:
```bash
chmod +x /home/twitch-analyzer/update_app.sh
```

## 🚨 Устранение неполадок

### Сервис не запускается

```bash
# Проверка логов
sudo journalctl -u twitch-analyzer.service --since "10 minutes ago"

# Проверка прав доступа
ls -la /home/twitch-analyzer/twitch_info/

# Проверка виртуального окружения
ls -la /home/twitch-analyzer/twitch_info/venv/bin/
```

### Проблемы с API

```bash
# Тестирование API вручную
cd /home/twitch-analyzer/twitch_info
source venv/bin/activate
python3 twitch_collector.py
```

### Проверка базы данных

```bash
# Подключение к базе данных
sqlite3 twitch_streams.db

# Проверка количества записей
sqlite> SELECT COUNT(*) FROM stream_events;
sqlite> .quit
```

## 📊 Регулярный анализ данных

Настройте cron job для автоматического анализа:

```bash
crontab -e
```

Добавьте строку для анализа каждое воскресенье в 23:00:
```bash
0 23 * * 0 cd /home/twitch-analyzer/twitch_info && source venv/bin/activate && python3 stream_analyzer.py >> analysis.log 2>&1
```

## 💡 Рекомендации для продакшена

1. **Безопасность**:
   - Используйте SSH ключи вместо паролей
   - Настройте fail2ban для защиты от брутфорса
   - Регулярно обновляйте систему

2. **Мониторинг**:
   - Настройте мониторинг дискового пространства
   - Отслеживайте использование CPU и памяти
   - Настройте уведомления при сбоях

3. **Резервное копирование**:
   - Регулярно копируйте базу данных
   - Создайте backup логов
   - Сохраняйте конфигурационные файлы

## ⚙️ Настройки производительности

Для серверов с ограниченными ресурсами в `.env`:
```env
CHECK_INTERVAL_MINUTES=30
TOP_STREAMERS_COUNT=25
```

---
🎯 **Готово!** Теперь ваш анализатор работает 24/7 и собирает данные о стримах Twitch!