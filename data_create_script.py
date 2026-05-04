from faker import Faker
import random
from datetime import datetime, timedelta
import pyodbc


SERVER = '.\\SQLEXPRESS'
DATABASE = 'SocialNetworkDB2'
conn_str = f'DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={SERVER};DATABASE={DATABASE};Trusted_Connection=yes;'

fake=Faker('en_US')

my_db = f'DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={SERVER};DATABASE={DATABASE};Trusted_Connection=yes;'

def connecting(db_string=my_db):
    """Устанавливает соединение с БД и возвращает курсор"""
    try:
        connection = pyodbc.connect(db_string, autocommit=True)
        cursor = connection.cursor()
        return cursor
    except Exception as e:
        print(f"Ошибка подключения: {e}")
        exit(1)

def get_random_date(start_year):
    start = datetime(start_year, 1, 1)
    end = datetime.now()
    return start + timedelta(seconds=random.randint(0, int((end - start).total_seconds())))


def create_data(user_count, photo_count, group_count, video_count, users_post_count, group_posts_count, messages_count):
    cursor=connecting(my_db)
    cursor.execute("SELECT DB_NAME()")
    current_db = cursor.fetchone()[0]
    print(f"Подключено к базе: {current_db}")
    #Добавление юзеров
    users_ids=[]
    for i in range(user_count):
        username=fake.user_name()+str(random.randint(1, 9999))
        email=fake.email()+str(random.randint(203, 28937))
        created_at=get_random_date(start_year=2005)
        avatar_url=fake.image_url()
        first_name=fake.first_name()
        last_name=fake.last_name()
        cursor.execute("insert into users(username, email, created_at, avatar_url, first_name, last_name) values(?, ?, ?,?,?,?)", (username, email, created_at, avatar_url, first_name, last_name))
        cursor.execute("SELECT SCOPE_IDENTITY()")
        user_id = cursor.fetchone()[0]
        users_ids.append(user_id)
    print(f"Добавлено {user_count} юзеров")



    cursor.execute("SELECT id FROM users ORDER BY id")
    users_ids = [row[0] for row in cursor.fetchall()]


    #добавление фото
    for i in range(photo_count):
        timestamp=get_random_date(start_year=2005)
        image=fake.image_url()
        user_id=random.choice(users_ids)
        cursor.execute("insert into photos(timestamp, image, user_id) values( ?, ?, ?)",  ( timestamp, image, user_id))
    print(f"Добавлено {photo_count} фото")


    #добавление  категорий для групп
    group_categories_ids=[]
    categories = ["Music", "Sports", "Gaming", "Photography", "Movies", "IT", "Metal", "Books"]
    
    for i, cat in enumerate(categories, 1):
        cursor.execute("""
            INSERT INTO group_category (name)
            VALUES ( ?)
        """, (cat))
        print(f"категория {i} добавлена")
    

    cursor.execute("SELECT id FROM group_category ORDER BY id")
    group_categories_ids = [row[0] for row in cursor.fetchall()]

    #добавление видео категорий
    video_categories_ids=[]
    video_categories=["Funny", "Humor", "Cats", "Technology", "music", "IT", "games", "sport"]

    for i, category in enumerate(video_categories, 1):
        cursor.execute("insert into video_category(name) values(?)", (category))
    

    cursor.execute("SELECT id FROM video_category ORDER BY id")
    video_categories_ids = [row[0] for row in cursor.fetchall()]
       

    group_names = [
        "Metal Heads", "Powerlifters", "Photography Club", "Big Data Enjoyers",
        "War Metal Brotherhood", "SQL Wizards", "Gym Rats", "Archgoat Fan Club",
        "Bolt Thrower Russia", "Death Metal Underground"
    ]
    
    groups_ids = []
    for i in range(group_count):
        name = group_names[i] if i < len(group_names) else fake.company()[:50]
        description = fake.text(max_nb_chars=200)
        created_by = random.choice(users_ids)
        category_id = random.choice(group_categories_ids)
        created_at = get_random_date(2005)
        
        cursor.execute("""
            INSERT INTO groups (name, description, date_of_creation, group_category_id, created_by)
            VALUES ( ?, ?, ?, ?, ?)
        """, (name, description, created_at, category_id, created_by))
    print(f"Добавлено {group_count} групп")

    cursor.execute("SELECT id FROM groups ORDER BY id")
    groups_ids = [row[0] for row in cursor.fetchall()]

    #Добавление дружбы
    statuses = ['pending', 'accepted', 'rejected', 'blocked']
    friends_count = 0
    
    for user_id in users_ids:
        num_friends = random.randint(3, 10)
        possible_friends = [u for u in users_ids if u != user_id]
        friends = random.sample(possible_friends, min(num_friends, len(possible_friends)))
        
        for friend_id in friends:
            status = random.choices(statuses, weights=[0.2, 0.7, 0.05, 0.05])[0]
            created_at = get_random_date(2024)
            updated_at = created_at + timedelta(days=random.randint(0, 30)) if status != 'pending' else None
            
            cursor.execute("""
                SELECT COUNT(*) FROM friends 
                WHERE user_id = ? AND friend_id = ?
            """, (user_id, friend_id))
            
            if cursor.fetchone()[0] == 0:
                cursor.execute("""
                    INSERT INTO friends (user_id, friend_id, status, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?)
                """, (user_id, friend_id, status, created_at, updated_at))
                friends_count += 1
    
    print(f"Добавлено {friends_count} дружеских связей")

    #Добавление видео
    video_titles = [
        "Bolt Thrower - The IVth Crusade", "Archgoat - Whore of Bethlehem",
        "Dying Fetus - Reign Supreme", "Darkthrone - Transilvanian Hunger",
        "Deadlift 300kg", "Squat PR", "Photography tips", "SQL Tutorial",
        "War Metal Compilation", "Gym Motivation"
    ]
    
    for i in range(video_count):
        title = random.choice(video_titles) + f" {i+1}"
        duration = random.randint(60, 600) 
        url = fake.url() + f"/video{i+1}"
        category_id = random.choice(video_categories_ids) if random.random() > 0.2 else None
        user_id = random.choice(users_ids)
        
        cursor.execute("""
            INSERT INTO videos (name, duration, url, category_id, user_id)
            VALUES (?, ?, ?, ?, ?)
        """, (title, duration, url, category_id, user_id))
    
    print(f"Добавлено {video_count} видео")

    #Добавление сообщений

    """Заполняет личные сообщения"""
    for i in range(messages_count):
        sender = random.choice(users_ids)
        receiver = random.choice([u for u in users_ids if u != sender])
        text = fake.text(max_nb_chars=200)
        created_at = get_random_date(2025)
        
        cursor.execute("""
            INSERT INTO messages (text, sender_id, receiver_id, timestamp)
            VALUES (?, ?, ?, ?)
        """, (text, sender, receiver, created_at))
    
    print(f"Добавлено {messages_count} сообщений")

    #Добавление постов в группы
    for i in range(group_posts_count):
        text = fake.sentence(nb_words=20)
        group_id = random.choice(groups_ids)
        user_id = random.choice(users_ids)
        created_at = get_random_date(2024)
        images = fake.image_url() if random.random() > 0.8 else None
        
        cursor.execute("""
            INSERT INTO group_posts (date, text, group_id, user_id, images)
            VALUES (?, ?, ?, ?, ?)
        """, (created_at, text, group_id, user_id, images))
    
    print(f"Добавлено {group_posts_count} постов в группах")

     #Добавление постов юзерам
    for i in range(users_post_count):
        date=get_random_date(2005)
        text=fake.text(325)
        images=fake.image_url()
        user_id=random.choice(users_ids)
        cursor.execute("insert into user_posts(date, text, images, user_id) values(?, ?, ?, ?)",  (date, text, images, user_id))
    print("Посты пользователей добавлены")
   
    #Добавление лайков
    cursor.execute("SELECT id FROM user_posts")
    user_post_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT id FROM group_posts")
    group_post_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT id FROM videos")
    video_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT id FROM photos")
    photo_ids = [row[0] for row in cursor.fetchall()]
    
    # Собираем все target'ы с типами
    targets = []
    for pid in user_post_ids:
        targets.append(('user_post', pid))
    for pid in group_post_ids:
        targets.append(('group_post', pid))
    for vid in video_ids:
        targets.append(('video', vid))
    for pid in photo_ids:
        targets.append(('photo', pid))
    
    like_pairs = set()  # для уникальности
    
    # Каждый пользователь ставит 5-20 лайков
    for user_id in users_ids:
        num_likes = random.randint(5, 20)
        sample_targets = random.sample(targets, min(num_likes, len(targets)))
        
        for target_type, target_id in sample_targets:
            pair = (user_id, target_id, target_type)
            if pair not in like_pairs:
                created_at = get_random_date(2025)
                cursor.execute("""
                    INSERT INTO likes (target_id, user_id, target_type, created_at)
                    VALUES  (?, ?, ?, ?)
                """, (target_id, user_id, target_type, created_at))
                like_pairs.add(pair)
    
    cursor.close()
    print("ГЕНЕРАЦИЯ ДАННЫХ ЗАВЕРШЕНА")
def clear_tables():
    cursor=connecting()
    print("Очищаем таблицы...")
    cursor.execute("DELETE FROM likes")
    cursor.execute("DELETE FROM group_posts")
    cursor.execute("DELETE FROM user_posts")
    cursor.execute("DELETE FROM photos")
    cursor.execute("DELETE FROM videos")
    cursor.execute("DELETE FROM friends")
    cursor.execute("DELETE FROM messages")
    cursor.execute("DELETE FROM groups")
    cursor.execute("DELETE FROM users")
    cursor.execute("DELETE FROM video_category")
    cursor.execute("DELETE FROM group_category")
    print("Таблицы очищены")
    cursor.close()


#вызов
clear_tables()
create_data(user_count=10000, photo_count=2000, group_count=1200, video_count=700, users_post_count=23000, group_posts_count=6000, messages_count=50000)




        


