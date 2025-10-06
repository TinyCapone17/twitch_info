#!/usr/bin/env python3
"""
Twitch Stream Data Analyzer
Анализирует собранные данные для определения оптимального времени стрима
"""

import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime, timezone
import numpy as np
from collections import defaultdict
import os

class StreamAnalyzer:
    def __init__(self, db_path='twitch_streams.db'):
        self.db_path = db_path
        
    def load_data(self):
        """Загружает данные из базы данных"""
        if not os.path.exists(self.db_path):
            print(f"Database file {self.db_path} not found!")
            return None, None
            
        conn = sqlite3.connect(self.db_path)
        
        # Загружаем события стримов
        events_query = """
        SELECT 
            stream_id, user_login, event_type, event_time, 
            viewer_count, game_name, duration_minutes
        FROM stream_events 
        ORDER BY event_time
        """
        
        events_df = pd.read_sql_query(events_query, conn)
        
        # Загружаем текущие активные стримы
        streams_query = """
        SELECT 
            stream_id, user_login, user_name, game_name, 
            viewer_count, started_at, recorded_at
        FROM streams
        """
        
        streams_df = pd.read_sql_query(streams_query, conn)
        
        conn.close()
        
        return events_df, streams_df
    
    def parse_datetime(self, df, datetime_column):
        """Парсит datetime колонку и добавляет дополнительные поля"""
        df[datetime_column] = pd.to_datetime(df[datetime_column])
        df[f'{datetime_column}_hour'] = df[datetime_column].dt.hour
        df[f'{datetime_column}_day_of_week'] = df[datetime_column].dt.dayofweek
        df[f'{datetime_column}_day_name'] = df[datetime_column].dt.day_name()
        return df
    
    def analyze_streaming_patterns(self, events_df):
        """Анализирует паттерны стриминга"""
        if events_df.empty:
            print("No stream events data available for analysis")
            return
            
        # Парсим время событий
        events_df = self.parse_datetime(events_df, 'event_time')
        
        # Анализируем только начала стримов
        start_events = events_df[events_df['event_type'] == 'start'].copy()
        
        if start_events.empty:
            print("No stream start events found")
            return
            
        print("=== АНАЛИЗ ВРЕМЕНИ НАЧАЛА СТРИМОВ ===")
        print(f"Всего проанализировано начал стримов: {len(start_events)}")
        print()
        
        # Анализ по часам
        hourly_stats = start_events.groupby('event_time_hour').agg({
            'stream_id': 'count',
            'viewer_count': ['mean', 'sum']
        }).round(2)
        
        print("Статистика по часам (UTC):")
        print("Час | Количество стримов | Средние зрители | Общие зрители")
        print("-" * 65)
        for hour in range(24):
            if hour in hourly_stats.index:
                count = hourly_stats.loc[hour, ('stream_id', 'count')]
                avg_viewers = hourly_stats.loc[hour, ('viewer_count', 'mean')]
                total_viewers = hourly_stats.loc[hour, ('viewer_count', 'sum')]
                print(f"{hour:2d}  | {count:15d}    | {avg_viewers:13.0f}   | {total_viewers:12.0f}")
        print()
        
        # Анализ по дням недели
        daily_stats = start_events.groupby('event_time_day_name').agg({
            'stream_id': 'count',
            'viewer_count': ['mean', 'sum']
        }).round(2)
        
        print("Статистика по дням недели:")
        print("День недели | Количество стримов | Средние зрители | Общие зрители")
        print("-" * 70)
        for day in ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']:
            if day in daily_stats.index:
                count = daily_stats.loc[day, ('stream_id', 'count')]
                avg_viewers = daily_stats.loc[day, ('viewer_count', 'mean')]
                total_viewers = daily_stats.loc[day, ('viewer_count', 'sum')]
                print(f"{day:11s} | {count:17d}  | {avg_viewers:13.0f}   | {total_viewers:12.0f}")
        
        # Находим оптимальные времена
        best_hours = hourly_stats.nlargest(5, ('viewer_count', 'mean'))
        print("\nТОП-5 часов с наибольшим средним количеством зрителей:")
        for hour, data in best_hours.iterrows():
            avg_viewers = data[('viewer_count', 'mean')]
            count = data[('stream_id', 'count')]
            print(f"- {hour:2d}:00 UTC - Средние зрители: {avg_viewers:.0f} (стримов: {count})")
            
        return start_events, hourly_stats, daily_stats
    
    def create_visualizations(self, start_events, hourly_stats, daily_stats):
        """Создает визуализации анализа"""
        if start_events is None or start_events.empty:
            print("No data available for visualizations")
            return
            
        plt.style.use('seaborn-v0_8')
        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(15, 12))
        
        # График 1: Количество стримов по часам
        hours = list(range(24))
        stream_counts = [hourly_stats.loc[h, ('stream_id', 'count')] if h in hourly_stats.index else 0 for h in hours]
        
        ax1.bar(hours, stream_counts, alpha=0.7, color='purple')
        ax1.set_title('Количество начатых стримов по часам (UTC)')
        ax1.set_xlabel('Час (UTC)')
        ax1.set_ylabel('Количество стримов')
        ax1.set_xticks(range(0, 24, 2))
        
        # График 2: Средние зрители по часам
        avg_viewers = [hourly_stats.loc[h, ('viewer_count', 'mean')] if h in hourly_stats.index else 0 for h in hours]
        
        ax2.plot(hours, avg_viewers, marker='o', linewidth=2, markersize=4, color='red')
        ax2.set_title('Среднее количество зрителей по часам (UTC)')
        ax2.set_xlabel('Час (UTC)')
        ax2.set_ylabel('Средние зрители')
        ax2.set_xticks(range(0, 24, 2))
        ax2.grid(True, alpha=0.3)
        
        # График 3: Количество стримов по дням недели
        if not daily_stats.empty:
            days_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
            daily_counts = [daily_stats.loc[day, ('stream_id', 'count')] if day in daily_stats.index else 0 for day in days_order]
            
            ax3.bar(range(len(days_order)), daily_counts, alpha=0.7, color='green')
            ax3.set_title('Количество стримов по дням недели')
            ax3.set_xlabel('День недели')
            ax3.set_ylabel('Количество стримов')
            ax3.set_xticks(range(len(days_order)))
            ax3.set_xticklabels([d[:3] for d in days_order])
        
        # График 4: Тепловая карта час-день
        if len(start_events) > 0:
            pivot_data = start_events.groupby(['event_time_day_of_week', 'event_time_hour']).size().unstack(fill_value=0)
            
            day_names = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс']
            
            sns.heatmap(pivot_data, ax=ax4, cmap='YlOrRd', 
                       yticklabels=day_names[:len(pivot_data.index)],
                       cbar_kws={'label': 'Количество стримов'})
            ax4.set_title('Тепловая карта: День недели vs Час')
            ax4.set_xlabel('Час (UTC)')
            ax4.set_ylabel('День недели')
        
        plt.tight_layout()
        plt.savefig('stream_analysis.png', dpi=300, bbox_inches='tight')
        print(f"\nГрафики сохранены в файл: stream_analysis.png")
        plt.show()
    
    def get_recommendations(self, hourly_stats, daily_stats):
        """Генерирует рекомендации для оптимального времени стрима"""
        print("\n=== РЕКОМЕНДАЦИИ ДЛЯ СТРИМИНГА ===")
        
        if hourly_stats.empty:
            print("Недостаточно данных для генерации рекомендаций")
            return
            
        # Лучшие часы по средним зрителям
        top_hours = hourly_stats.nlargest(3, ('viewer_count', 'mean'))
        print("\nЛучшие часы для начала стрима (UTC):")
        for i, (hour, data) in enumerate(top_hours.iterrows(), 1):
            avg_viewers = data[('viewer_count', 'mean')]
            print(f"{i}. {hour:2d}:00 - {hour+1:2d}:00 UTC (Средние зрители: {avg_viewers:.0f})")
        
        # Конвертируем в московское время (UTC+3)
        print("\nВ московском времени (UTC+3):")
        for i, (hour, data) in enumerate(top_hours.iterrows(), 1):
            moscow_hour = (hour + 3) % 24
            avg_viewers = data[('viewer_count', 'mean')]
            print(f"{i}. {moscow_hour:2d}:00 - {moscow_hour+1:2d}:00 МСК (Средние зрители: {avg_viewers:.0f})")
        
        # Лучшие дни недели
        if not daily_stats.empty:
            top_days = daily_stats.nlargest(3, ('viewer_count', 'mean'))
            print("\nЛучшие дни недели:")
            for i, (day, data) in enumerate(top_days.iterrows(), 1):
                avg_viewers = data[('viewer_count', 'mean')]
                print(f"{i}. {day} (Средние зрители: {avg_viewers:.0f})")
    
    def analyze_competition(self, events_df):
        """Анализирует конкуренцию по играм"""
        if events_df.empty:
            return
            
        print("\n=== АНАЛИЗ КОНКУРЕНЦИИ ПО ИГРАМ ===")
        
        start_events = events_df[events_df['event_type'] == 'start'].copy()
        if start_events.empty:
            return
            
        game_stats = start_events.groupby('game_name').agg({
            'stream_id': 'count',
            'viewer_count': ['mean', 'sum']
        }).round(2)
        
        # Топ игр по количеству стримов
        top_games_count = game_stats.nlargest(10, ('stream_id', 'count'))
        print("\nТОП-10 игр по количеству стримов:")
        for game, data in top_games_count.iterrows():
            count = data[('stream_id', 'count')]
            avg_viewers = data[('viewer_count', 'mean')]
            print(f"- {game}: {count} стримов (средние зрители: {avg_viewers:.0f})")
        
        # Топ игр по средним зрителям
        top_games_viewers = game_stats.nlargest(10, ('viewer_count', 'mean'))
        print("\nТОП-10 игр по средним зрителям:")
        for game, data in top_games_viewers.iterrows():
            count = data[('stream_id', 'count')]
            avg_viewers = data[('viewer_count', 'mean')]
            print(f"- {game}: {avg_viewers:.0f} средних зрителей ({count} стримов)")

def main():
    """Основная функция анализа"""
    analyzer = StreamAnalyzer()
    
    print("Загружаем данные из базы...")
    events_df, streams_df = analyzer.load_data()
    
    if events_df is None:
        return
    
    if events_df.empty:
        print("В базе данных пока нет событий стримов.")
        print("Запустите twitch_collector.py несколько раз с интервалом, чтобы собрать данные.")
        return
    
    # Основной анализ времени
    start_events, hourly_stats, daily_stats = analyzer.analyze_streaming_patterns(events_df)
    
    # Создаем визуализации
    try:
        analyzer.create_visualizations(start_events, hourly_stats, daily_stats)
    except Exception as e:
        print(f"Ошибка при создании графиков: {e}")
    
    # Генерируем рекомендации
    analyzer.get_recommendations(hourly_stats, daily_stats)
    
    # Анализ конкуренции
    analyzer.analyze_competition(events_df)
    
    print(f"\nАнализ завершен! Проанализировано {len(events_df)} событий.")

if __name__ == '__main__':
    main()