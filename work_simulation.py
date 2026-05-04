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
DATABASE = 'SocialNetworkDB2' 
conn_str = f'DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={SERVER};DATABASE={DATABASE};Trusted_Connection=yes;'
fake = Faker('en_US')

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

USER_IDS = []
POST_IDS = []
GROUP_IDS = []
VIDEO_IDS = []
PHOTO_IDS = []

async def load_real_ids(pool):
    global USER_IDS, POST_IDS, GROUP_IDS, VIDEO_IDS, PHOTO_IDS
    async with pool.acquire() as conn:
        async with conn.cursor() as cursor:
            
            await cursor.execute("SELECT id FROM users ORDER BY id")
            USER_IDS = [row[0] for row in await cursor.fetchall()]
            print(f"  Загружено пользователей: {len(USER_IDS)} (ID: {USER_IDS[0] if USER_IDS else 'None'} - {USER_IDS[-1] if USER_IDS else 'None'})")
            
            
            await cursor.execute("SELECT id FROM user_posts ORDER BY id")
            POST_IDS = [row[0] for row in await cursor.fetchall()]
            print(f"  Загружено постов: {len(POST_IDS)}")
            
            
            await cursor.execute("SELECT id FROM groups ORDER BY id")
            GROUP_IDS = [row[0] for row in await cursor.fetchall()]
            print(f"  Загружено групп: {len(GROUP_IDS)}")
            
            
            await cursor.execute("SELECT id FROM videos ORDER BY id")
            VIDEO_IDS = [row[0] for row in await cursor.fetchall()]
            print(f"  Загружено видео: {len(VIDEO_IDS)}")
            
            
            await cursor.execute("SELECT id FROM photos ORDER BY id")
            PHOTO_IDS = [row[0] for row in await cursor.fetchall()]
            print(f"  Загружено фото: {len(PHOTO_IDS)}")
    
    if not USER_IDS:
        print("❌ ОШИБКА: В базе нет пользователей! Сначала запустите data_create_script.py")
        exit(1)

def random_user():
    return (random.choice(USER_IDS),)

def random_users_pair():
    if len(USER_IDS) < 2:
        return (1, 2)
    u1 = random.choice(USER_IDS)
    u2 = random.choice([x for x in USER_IDS if x != u1])
    return (u1, u2)

def random_message():
    if len(USER_IDS) < 2:
        return (1, 2, "test")
    return (
        random.choice(USER_IDS),
        random.choice([x for x in USER_IDS if x != random.choice(USER_IDS)]),
        fake.sentence()
    )

def random_like():
    all_targets = []
    for pid in POST_IDS:
        all_targets.append(('user_post', pid))
    for vid in VIDEO_IDS:
        all_targets.append(('video', vid))
    for pid in PHOTO_IDS:
        all_targets.append(('photo', pid))
    
    if not all_targets:
        return (1, 1, 'user_post')
    
    target_type, target_id = random.choice(all_targets)
    return (random.choice(USER_IDS), target_id, target_type)

def random_search():
    return (f"%{random.choice(['john', 'metal', 'photo', 'sql'])}%",)

def random_post():
    return (
        random.choice(USER_IDS),
        fake.sentence(),
        fake.image_url() if random.random() > 0.5 else None
    )

def random_avatar():
    return (
        fake.image_url(),
        random.choice(USER_IDS)
    )

def random_video():
    return (
        random.choice(USER_IDS),
        fake.catch_phrase(),
        fake.url(),
        random.choice([1,2,3,4,5]) if VIDEO_IDS else 1
    )

queries = [
    DBQuery(
        "Новые сообщения",
        "SELECT TOP 20 * FROM messages WHERE receiver_id = ? ORDER BY timestamp DESC",
        2,
        lambda: (random.choice(USER_IDS) if USER_IDS else 1,)
    ),
    
    DBQuery(
        "Отправка сообщения",
        """INSERT INTO messages (sender_id, receiver_id, text, timestamp) 
           VALUES (?, ?, ?, GETDATE())""", 
        3,
        lambda: (
            random.choice(USER_IDS) if USER_IDS else 1,
            random.choice([x for x in USER_IDS if x != (random.choice(USER_IDS) if USER_IDS else 1)]) if len(USER_IDS) > 1 else 2,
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
        lambda: (random.choice(USER_IDS) if USER_IDS else 1,)
    ),
    
    DBQuery(
        "Поставить лайк",
        """INSERT INTO likes (user_id, target_id, target_type, created_at) 
           VALUES (?, ?, ?, GETDATE())""",  
        7,
        lambda: random_like()
    ),

    DBQuery(
    "Добавить пользователя",
    """INSERT INTO users (username, email, created_at, avatar_url, first_name, last_name) 
       VALUES (?, ?, GETDATE(), ?, ?, ?)""",
    45,  # частота: каждые 45 секунд
    lambda: (
        fake.user_name() + str(random.randint(1, 9999)),
        fake.email(),
        fake.image_url(),
        fake.first_name(),
        fake.last_name()
    )
),
    
    DBQuery(
        "Создать пост",
        """INSERT INTO user_posts (user_id, text, images, date) 
           VALUES (?, ?, ?, GETDATE())""",  
        15,
        lambda: (
            random.choice(USER_IDS) if USER_IDS else 1,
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
        """INSERT INTO friends (user_id, friend_id, status, created_at) 
           VALUES (?, ?, 'pending', GETDATE())""",  
        30,
        lambda: (
            random.choice(USER_IDS) if USER_IDS else 1,
            random.choice([x for x in USER_IDS if x != (random.choice(USER_IDS) if USER_IDS else 1)]) if len(USER_IDS) > 1 else 2
        )
    ),
    
    DBQuery(
        "Обновить аватар",
        "UPDATE users SET avatar_url = ? WHERE id = ?", 
        60,
        lambda: (fake.image_url(), random.choice(USER_IDS) if USER_IDS else 1)
    ),
    
    DBQuery(
        "Статистика групп",
        """
        SELECT g.name, COUNT(DISTINCT up.user_id) as activity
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
        """INSERT INTO videos (user_id, name, url, category_id, duration) 
           VALUES (?, ?, ?, ?, ?)""",  
        120,
        lambda: (
            random.choice(USER_IDS) if USER_IDS else 1,
            fake.catch_phrase(),
            fake.url(),
            random.choice([1,2,3,4,5]),
            random.randint(60, 600)
        )
    ),
    
    DBQuery(
        "Удалить сообщение",
        "DELETE FROM messages WHERE id = ?",
        300,
        lambda: (random.randint(1, 10000),) 
    ),
    
    DBQuery(
        "Сменить email",
        "UPDATE users SET email = ? WHERE id = ?",
        600,
        lambda: (fake.email(), random.choice(USER_IDS) if USER_IDS else 1)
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
        lambda: (
            random.choice(USER_IDS) if USER_IDS else 1,
            random.choice([x for x in USER_IDS if x != (random.choice(USER_IDS) if USER_IDS else 1)]) if len(USER_IDS) > 1 else 2
        )
    ),
]

async def worker(query, pool, stats):
    """Воркер для одного типа запросов"""
    while True:
        start_time = time.time()
        success, result = await query.execute(pool)
        execution_time = time.time() - start_time
        
        status = "+" if success else "-"
        print(f"[{datetime.now().strftime('%H:%M:%S')}] {status} {query.name:25} | "
              f"время: {execution_time*1000:6.1f}мс | результат: {result}")
        
        stats['total'] += 1
        if success:
            stats['success'] += 1
        else:
            stats['errors'] += 1
        
        await asyncio.sleep(query.frequency)

async def monitor(stats):
    last_total = 0
    last_time = time.time()
    
    while True:
        await asyncio.sleep(10)
        current_time = time.time()
        current_total = stats['total']
        
        requests_per_sec = (current_total - last_total) / (current_time - last_time)
        
        print("\n" + "="*70)
        print(f"СТАТИСТИКА ЗА ПОСЛЕДНИЕ 10 СЕКУНД")
        print(f"   Всего запросов: {stats['total']} (+{current_total - last_total})")
        print(f"   Успешно: {stats['success']}")
        print(f"   Ошибок: {stats['errors']}")
        print(f"   RPS: {requests_per_sec:.1f} запросов/сек")
        if stats['total'] > 0:
            print(f"   Процент успеха: {stats['success']/stats['total']*100:.1f}%")
        print("="*70 + "\n")
        
        last_total = current_total
        last_time = current_time

async def main():
    
    pool = await aioodbc.create_pool(
        dsn=conn_str,
        loop=asyncio.get_event_loop(),
        minsize=10,
        maxsize=30,
        autocommit=True
    )
    
    await load_real_ids(pool)
    
    print(f"\nЗапущено {len(queries)} типов запросов")
    print("="*70 + "\n")
    
    stats = {'total': 0, 'success': 0, 'errors': 0}
    
    try:
        tasks = []
        for query in queries:
            tasks.append(asyncio.create_task(worker(query, pool, stats)))
        
        tasks.append(asyncio.create_task(monitor(stats)))
        
        await asyncio.gather(*tasks)
        
    except KeyboardInterrupt:
        print("\n\n⏹️  Остановка по запросу...")
    finally:
        pool.close()
        await pool.wait_closed()
        
        print("\n" + "="*70)
        print(f"   Всего запросов: {stats['total']}")
        print(f"   Успешно: {stats['success']}")
        print(f"   Ошибок: {stats['errors']}")
        if stats['total'] > 0:
            print(f"   Процент успеха: {stats['success']/stats['total']*100:.1f}%")
        print("="*70)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nПрограмма завершена")