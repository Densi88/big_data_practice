import asyncio
import aiohttp
import pyodbc
import random
import time
from datetime import datetime
import aioodbc
import numpy as np
from faker import Faker


SERVER = '.\\SQLEXPRESS'
DATABASE = 'SocialNetworkDB'
conn_str = f'DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={SERVER};DATABASE={DATABASE};Trusted_Connection=yes;'
fake=Faker('en_US')


class DBQuery:
    def __init__(self, name, query, frequency_seconds, params_generator):
        self.name = name
        self.query = query
        self.frequency = frequency_seconds
        self.params_gen = params_generator
        self.last_run = 0
        self.total_executions = 0
        self.total_errors = 0
        
    async def execute(self, pool):
        """Выполняет запрос"""
        try:
            async with pool.acquire() as conn:
                async with conn.cursor() as cursor:
                    params = self.params_gen()
                    
                    if self.query.strip().upper().startswith('SELECT'):
                        await cursor.execute(self.query, params)
                        rows = await cursor.fetchall()
                        result = f"получено {len(rows)} строк"
                    else:
                        await cursor.execute(self.query, params)
                        await conn.commit()
                        result = f"затронуто {cursor.rowcount} строк"
                    
                    self.total_executions += 1
                    return True, result
                    
        except Exception as e:
            self.total_errors += 1
            return False, str(e)


user_ids = list(range(1, 10000))  
post_ids = list(range(1, 5001))
group_ids = list(range(1, 1201))
target_types = ['user_post', 'group_post', 'video', 'photo']

async def get_max_ids(pool):
    """Получает максимальные ID из таблиц"""
    async with pool.acquire() as conn:
        async with conn.cursor() as cursor:
            await cursor.execute("SELECT ISNULL(MAX(id), 0) FROM users")
            max_user = (await cursor.fetchone())[0]
            
            await cursor.execute("SELECT ISNULL(MAX(id), 0) FROM user_posts")
            max_post = (await cursor.fetchone())[0]
            
            await cursor.execute("SELECT ISNULL(MAX(id), 0) FROM groups")
            max_group = (await cursor.fetchone())[0]
            
            return max_user, max_post, max_group

def random_user():
    return (random.choice(user_ids),)

def random_users_pair():
    u1 = random.choice(user_ids)
    u2 = random.choice([x for x in user_ids if x != u1])
    return (u1, u2)

def random_message():
    return (
        random.choice(user_ids),
        random.choice([x for x in user_ids if x != random.choice(user_ids)]),
        fake.sentence()
    )

def random_like():
    return (
        random.choice(user_ids),
        random.choice(post_ids),
        random.choice(target_types)
    )

def random_search():
    return (f"%{random.choice(['john', 'metal', 'photo', 'sql'])}%",)

def random_post():
    return (
        random.choice(user_ids),
        fake.sentence(),
        fake.image_url() if random.random() > 0.5 else None
    )

def random_avatar():
    return (
        fake.image_url(),
        random.choice(user_ids)
    )

def random_video():
    return (
        random.choice(user_ids),
        fake.catch_phrase(),
        fake.url(),
        random.choice([1,2,3,4,5])
    )

queries = [
    DBQuery(
        "Новые сообщения",
        "SELECT TOP 20 * FROM messages WHERE receiver_id = ? ORDER BY timestamp DESC",
        2,
        lambda: (random.choice(user_ids),)
    ),
    
    DBQuery(
        "Отправка сообщения",
        """
        DECLARE @next_id BIGINT;
        SELECT @next_id = ISNULL(MAX(id), 0) + 1 FROM messages;
        INSERT INTO messages (id, sender_id, receiver_id, text) 
        VALUES (@next_id, ?, ?, ?)
        """,
        3,
        lambda: (
            random.choice(user_ids),
            random.choice([x for x in user_ids if x != random.choice(user_ids)]),
            fake.sentence()
        )
    ),
    
    DBQuery(
        "Лента новостей",
        """
        SELECT TOP 10 * FROM user_posts 
        WHERE user_id IN (
            SELECT friend_id FROM friends 
            WHERE user_id = ? AND status = 'accepted'
        ) 
        ORDER BY date DESC
        """,
        1,
        lambda: (random.choice(user_ids),)
    ),
    
    DBQuery(
        "Поставить лайк",
        """
        DECLARE @next_id BIGINT;
        SELECT @next_id = ISNULL(MAX(id), 0) + 1 FROM likes;
        INSERT INTO likes (id, user_id, target_id, target_type) 
        VALUES (@next_id, ?, ?, ?)
        """,
        7,
        lambda: (
            random.choice(user_ids),
            random.choice(post_ids),
            random.choice(target_types)
        )
    ),
    
    DBQuery(
        "Непрочитанные сообщения",
        "SELECT COUNT(*) FROM messages WHERE receiver_id = ?",
        8,
        lambda: (random.choice(user_ids),)
    ),
    
    DBQuery(
        "Создать пост",
        """
        DECLARE @next_id BIGINT;
        SELECT @next_id = ISNULL(MAX(id), 0) + 1 FROM user_posts;
        INSERT INTO user_posts (id, user_id, text, images, date) 
        VALUES (@next_id, ?, ?, ?, GETDATE())
        """,
        15,
        lambda: (
            random.choice(user_ids),
            fake.sentence(),
            fake.image_url() if random.random() > 0.5 else None
        )
    ),
    
    DBQuery(
        "Поиск пользователей",
        "SELECT TOP 10 * FROM users WHERE username LIKE ? OR email LIKE ?",
        20,
        lambda: (f"%{random.choice(['a','e','o'])}%", f"%{random.choice(['@gmail','@yahoo'])}%")
    ),
    
    DBQuery(
        "Добавить в друзья",
        """
        DECLARE @next_id BIGINT;
        SELECT @next_id = ISNULL(MAX(id), 0) + 1 FROM friends;
        INSERT INTO friends (id, user_id, friend_id, status, created_at) 
        VALUES (@next_id, ?, ?, 'pending', GETDATE())
        """,
        30,
        lambda: (random.choice(user_ids), random.choice([x for x in user_ids if x != random.choice(user_ids)]))
    ),
    
    DBQuery(
        "Обновить аватар",
        "UPDATE profiles SET avatar_url = ? WHERE user_id = ?",
        60,
        lambda: (fake.image_url(), random.choice(user_ids))
    ),
    
    DBQuery(
        "Статистика групп",
        """
        SELECT g.name, COUNT( DISTINCT up.user_id) as activity
        FROM groups g
        LEFT JOIN group_posts gp ON g.id = gp.group_id
        LEFT JOIN user_posts up ON up.user_id = gp.user_id
        GROUP BY g.id, g.name
        """,
        90,
        lambda: ()
    ),
    
    DBQuery(
        "Загрузить видео",
        """
        DECLARE @next_id BIGINT;
        SELECT @next_id = ISNULL(MAX(id), 0) + 1 FROM videos;
        INSERT INTO videos (id, user_id, name, url, category_id) 
        VALUES (@next_id, ?, ?, ?, ?)
        """,
        120,
        lambda: (
            random.choice(user_ids),
            fake.catch_phrase(),
            fake.url(),
            random.choice([1,2,3,4,5])
        )
    ),
    
    DBQuery(
        "Удалить сообщение",
        "DELETE FROM messages WHERE id = ?",
        300,
        lambda: (random.choice(range(1, 10001)),)
    ),
    
    DBQuery(
        "Сменить email",
        "UPDATE users SET email = ? WHERE id = ?",
        600,
        lambda: (fake.email(), random.choice(user_ids))
    ),
    
    DBQuery(
        "Топ видео",
        """
        SELECT TOP 10 target_id, COUNT(*) as likes 
        FROM likes 
        WHERE target_type = 'video' 
        GROUP BY target_id 
        ORDER BY COUNT(*) DESC
        """,
        900,
        lambda: ()
    ),
    
    DBQuery(
        "Удалить из друзей",
        "DELETE FROM friends WHERE user_id = ? AND friend_id = ?",
        1800,
        lambda: (random.choice(user_ids), random.choice([x for x in user_ids if x != random.choice(user_ids)]))
    ),
]

async def worker(query, pool, stats):
    """Воркер для одного типа запросов"""
    while True:
        start_time = time.time()
        success, result = await query.execute(pool)
        execution_time = time.time() - start_time
        
        # Логируем
        status = "+" if success else "-"
        print(f"[{datetime.now().strftime('%H:%M:%S')}] {status} {query.name:20} | "
              f"время: {execution_time*1000:5.1f}мс | результат: {result}")
        
        # Обновляем статистику
        stats['total'] += 1
        if success:
            stats['success'] += 1
        else:
            stats['errors'] += 1
        
        # Ждем перед следующим выполнением
        await asyncio.sleep(query.frequency)

async def monitor(stats):
    """Мониторинг общей статистики"""
    while True:
        await asyncio.sleep(10)
        print("\n" + "="*60)
        print(f"СТАТИСТИКА ЗА 10 СЕКУНД")
        print(f"   Всего запросов: {stats['total']}")
        print(f"   Успешно: {stats['success']}")
        print(f"   Ошибок: {stats['errors']}")
        print(f"   Процент успеха: {stats['success']/stats['total']*100:.1f}%")
        print("="*60 + "\n")

async def main():
    """Главная функция"""
    print("Запуск симуляции асинхронной нагрузки...")
    print(f"Запущено {len(queries)} типов запросов")
    print("="*60)
    
    pool = await aioodbc.create_pool(
        dsn=conn_str,
        loop=asyncio.get_event_loop(),
        minsize=5,
        maxsize=20
    )
    
    stats = {'total': 0, 'success': 0, 'errors': 0}
    
    try:
        tasks = []
        for query in queries:
            tasks.append(asyncio.create_task(worker(query, pool, stats)))
        
        tasks.append(asyncio.create_task(monitor(stats)))
        
        await asyncio.gather(*tasks)
        
    except KeyboardInterrupt:
        print("\nОстановка по запросу...")
    finally:
        pool.close()
        await pool.wait_closed()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nПрограмма завершена")