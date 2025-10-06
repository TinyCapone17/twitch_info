#!/usr/bin/env python3
"""
Twitch Stream Data Collector
Собирает данные о стримах топовых стримеров для анализа оптимального времени
"""

import requests
import sqlite3
import json
import os
import time
from datetime import datetime, timezone
from dotenv import load_dotenv
import logging

# Загружаем переменные окружения
load_dotenv()

class TwitchAPI:
    def __init__(self):
        self.client_id = os.getenv('TWITCH_CLIENT_ID')
        self.client_secret = os.getenv('TWITCH_CLIENT_SECRET')
        self.access_token = None
        self.headers = {}
        
        # Настройка логирования
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('twitch_collector.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        
    def get_app_access_token(self):
        """Получает app access token для Twitch API"""
        url = 'https://id.twitch.tv/oauth2/token'
        params = {
            'client_id': self.client_id,
            'client_secret': self.client_secret,
            'grant_type': 'client_credentials'
        }
        
        try:
            response = requests.post(url, params=params)
            response.raise_for_status()
            data = response.json()
            self.access_token = data['access_token']
            self.headers = {
                'Client-ID': self.client_id,
                'Authorization': f'Bearer {self.access_token}',
                'Accept': 'application/json'
            }
            self.logger.info("Successfully obtained access token")
            return True
        except Exception as e:
            self.logger.error(f"Failed to get access token: {e}")
            return False
    
    def get_top_streams(self, count=50):
        """Получает топовые стримы"""
        url = 'https://api.twitch.tv/helix/streams'
        params = {
            'first': count,
            'type': 'live'
        }
        
        try:
            response = requests.get(url, headers=self.headers, params=params)
            response.raise_for_status()
            data = response.json()
            return data.get('data', [])
        except Exception as e:
            self.logger.error(f"Failed to get top streams: {e}")
            return []
    
    def get_user_info(self, user_ids):
        """Получает информацию о пользователях"""
        if not user_ids:
            return []
            
        url = 'https://api.twitch.tv/helix/users'
        params = {'id': user_ids}
        
        try:
            response = requests.get(url, headers=self.headers, params=params)
            response.raise_for_status()
            data = response.json()
            return data.get('data', [])
        except Exception as e:
            self.logger.error(f"Failed to get user info: {e}")
            return []

class StreamDatabase:
    def __init__(self, db_path='twitch_streams.db'):
        self.db_path = db_path
        self.init_database()
        
    def init_database(self):
        """Инициализирует базу данных"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Таблица для стримов
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS streams (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                stream_id TEXT UNIQUE,
                user_id TEXT,
                user_login TEXT,
                user_name TEXT,
                game_id TEXT,
                game_name TEXT,
                title TEXT,
                viewer_count INTEGER,
                started_at TEXT,
                language TEXT,
                thumbnail_url TEXT,
                tag_ids TEXT,
                is_mature BOOLEAN,
                recorded_at TEXT,
                timezone_offset INTEGER
            )
        ''')
        
        # Таблица для отслеживания изменений статуса стримов
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS stream_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                stream_id TEXT,
                user_id TEXT,
                user_login TEXT,
                event_type TEXT,  -- 'start', 'end', 'update'
                event_time TEXT,
                viewer_count INTEGER,
                game_name TEXT,
                duration_minutes INTEGER
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def save_stream_data(self, streams_data):
        """Сохраняет данные о стримах"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        current_time = datetime.now(timezone.utc).isoformat()
        
        # Получаем текущие активные стримы
        cursor.execute('SELECT stream_id FROM streams')
        existing_streams = set(row[0] for row in cursor.fetchall())
        
        new_streams = set()
        
        for stream in streams_data:
            stream_id = stream['id']
            new_streams.add(stream_id)
            
            # Сохраняем или обновляем данные о стриме
            cursor.execute('''
                INSERT OR REPLACE INTO streams (
                    stream_id, user_id, user_login, user_name, game_id, game_name,
                    title, viewer_count, started_at, language, thumbnail_url,
                    tag_ids, is_mature, recorded_at, timezone_offset
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                stream_id, stream['user_id'], stream['user_login'],
                stream['user_name'], stream['game_id'], stream['game_name'],
                stream['title'], stream['viewer_count'], stream['started_at'],
                stream['language'], stream['thumbnail_url'],
                json.dumps(stream.get('tag_ids', [])), stream['is_mature'],
                current_time, 0  # timezone_offset для будущего использования
            ))
            
            # Если это новый стрим, записываем событие начала
            if stream_id not in existing_streams:
                # Вычисляем продолжительность стрима
                started_at = datetime.fromisoformat(stream['started_at'].replace('Z', '+00:00'))
                duration = (datetime.now(timezone.utc) - started_at).total_seconds() / 60
                
                cursor.execute('''
                    INSERT INTO stream_events (
                        stream_id, user_id, user_login, event_type,
                        event_time, viewer_count, game_name, duration_minutes
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    stream_id, stream['user_id'], stream['user_login'], 'start',
                    stream['started_at'], stream['viewer_count'], stream['game_name'], duration
                ))
        
        # Находим завершившиеся стримы
        ended_streams = existing_streams - new_streams
        for stream_id in ended_streams:
            cursor.execute('''
                SELECT user_id, user_login, started_at, game_name
                FROM streams WHERE stream_id = ?
            ''', (stream_id,))
            
            result = cursor.fetchone()
            if result:
                user_id, user_login, started_at, game_name = result
                # Вычисляем длительность стрима
                start_time = datetime.fromisoformat(started_at.replace('Z', '+00:00'))
                duration = (datetime.now(timezone.utc) - start_time).total_seconds() / 60
                
                cursor.execute('''
                    INSERT INTO stream_events (
                        stream_id, user_id, user_login, event_type,
                        event_time, viewer_count, game_name, duration_minutes
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    stream_id, user_id, user_login, 'end',
                    current_time, 0, game_name, duration
                ))
            
            # Удаляем завершившийся стрим из активных
            cursor.execute('DELETE FROM streams WHERE stream_id = ?', (stream_id,))
        
        conn.commit()
        conn.close()
        
        return len(streams_data), len(new_streams), len(ended_streams)

def main():
    """Основная функция сбора данных"""
    # Проверяем наличие конфигурации
    if not os.getenv('TWITCH_CLIENT_ID') or not os.getenv('TWITCH_CLIENT_SECRET'):
        print("ERROR: Please set TWITCH_CLIENT_ID and TWITCH_CLIENT_SECRET in .env file")
        print("To get these credentials:")
        print("1. Go to https://dev.twitch.tv/console/apps")
        print("2. Create a new application")
        print("3. Copy Client ID and Client Secret to .env file")
        return
    
    # Инициализируем компоненты
    twitch_api = TwitchAPI()
    database = StreamDatabase()
    
    # Получаем токен доступа
    if not twitch_api.get_app_access_token():
        print("Failed to authenticate with Twitch API")
        return
    
    # Собираем данные
    print("Collecting stream data...")
    streams = twitch_api.get_top_streams(count=int(os.getenv('TOP_STREAMERS_COUNT', 50)))
    
    if not streams:
        print("No streams found")
        return
    
    # Сохраняем данные
    total, new, ended = database.save_stream_data(streams)
    
    print(f"Data collection complete:")
    print(f"- Total active streams: {total}")
    print(f"- New streams detected: {new}")
    print(f"- Ended streams detected: {ended}")
    print(f"- Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

if __name__ == '__main__':
    main()