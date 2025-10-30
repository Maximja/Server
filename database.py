import os
import psycopg2
from datetime import datetime
from urllib.parse import urlparse

class Database:
    def __init__(self):
        self.connection_string = self.get_connection_string()
        self.init_db()

    def get_connection_string(self):
        """Получаем строку подключения из переменных окружения"""
        if os.getenv('DATABASE_URL'):
            # Для Render PostgreSQL
            db_url = os.getenv('DATABASE_URL')
            if db_url.startswith('postgres://'):
                db_url = db_url.replace('postgres://', 'postgresql://', 1)
            return db_url
        else:
            # Для локальной разработки
            return "postgresql://username:password@localhost/taxi_bot"

    def get_connection(self):
        """Создаем подключение к PostgreSQL"""
        return psycopg2.connect(self.connection_string)

    def init_db(self):
        """Создаем таблицы если их нет"""
        conn = self.get_connection()
        cursor = conn.cursor()

        # Таблица проблем
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS problems (
                id SERIAL PRIMARY KEY,
                driver_id INTEGER NOT NULL,
                driver_name TEXT NOT NULL,
                car_brand TEXT NOT NULL,
                car_number TEXT NOT NULL,
                problem_type TEXT NOT NULL,
                description TEXT NOT NULL,
                status TEXT DEFAULT 'актуально',
                created_at TIMESTAMP DEFAULT NOW(),
                resolved_at TIMESTAMP NULL
            )
        ''')

        conn.commit()
        conn.close()

    def add_problem(self, driver_id, driver_name, car_brand, car_number, problem_type, description):
        """Добавляем новую проблему"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO problems 
            (driver_id, driver_name, car_brand, car_number, problem_type, description)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING id
        ''', (driver_id, driver_name, car_brand, car_number, problem_type, description))

        problem_id = cursor.fetchone()[0]
        conn.commit()
        conn.close()
        return problem_id

    def get_problems(self, status=None):
        """Получаем проблемы (все или по статусу)"""
        conn = self.get_connection()
        cursor = conn.cursor()

        if status:
            cursor.execute('''
                SELECT * FROM problems WHERE status = %s ORDER BY created_at DESC
            ''', (status,))
        else:
            cursor.execute('SELECT * FROM problems ORDER BY created_at DESC')

        problems = cursor.fetchall()
        conn.close()
        return problems

    def update_status(self, problem_id, status):
        """Обновляем статус проблемы"""
        conn = self.get_connection()
        cursor = conn.cursor()

        resolved_at = datetime.now() if status == 'решено' else None

        cursor.execute('''
            UPDATE problems 
            SET status = %s, resolved_at = %s
            WHERE id = %s
        ''', (status, resolved_at, problem_id))

        conn.commit()
        conn.close()

    def get_stats(self):
        """Статистика по проблемам"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            SELECT 
                COUNT(*) as total,
                SUM(CASE WHEN status = 'актуально' THEN 1 ELSE 0 END) as active,
                SUM(CASE WHEN status = 'решено' THEN 1 ELSE 0 END) as resolved
            FROM problems
        ''')

        stats = cursor.fetchone()
        conn.close()
        return stats

    def get_problem(self, problem_id):
        """Получить конкретную проблему по ID"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('SELECT * FROM problems WHERE id = %s', (problem_id,))
        problem = cursor.fetchone()
        conn.close()
        return problem

    def delete_problem(self, problem_id):
        """Удалить проблему"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('DELETE FROM problems WHERE id = %s', (problem_id,))
        conn.commit()
        conn.close()