import pyodbc
import pymongo
from pymongo import MongoClient
from datetime import datetime

SOURCE_SERVER = '.\\SQLEXPRESS'
SOURCE_DATABASE = 'SocialNetworkDB2'

source_conn = pyodbc.connect(
    f'DRIVER={{ODBC Driver 17 for SQL Server}};'
    f'SERVER={SOURCE_SERVER};DATABASE={SOURCE_DATABASE};Trusted_Connection=yes;'
)
source_cursor = source_conn.cursor()
mongo_client = MongoClient('mongodb://localhost:27017/')
db = mongo_client['SocialNetwork']
print("Очистка коллекций")
db.users.drop()
db.groups.drop()
db.videos.drop()
db.message_buckets.drop()
db.likes.drop()
db.friends.drop()
print("Перенос пользователей с фото и постами")

source_cursor.execute("""
    SELECT 
        u.id, u.username, u.email, u.first_name, u.last_name, u.created_at,
        p.id as photo_id, p.image as photo_url, p.timestamp as photo_date,
        up.id as post_id, up.text as post_text, up.date as post_date, up.images as post_images
    FROM users u
    LEFT JOIN photos p ON u.id = p.user_id
    LEFT JOIN user_posts up ON u.id = up.user_id
    ORDER BY u.id
""")

users_dict = {}
for row in source_cursor:
    user_id = row[0]
    
    if user_id not in users_dict:
        users_dict[user_id] = {
            "_id": user_id,
            "user_id": user_id,
            "username": row[1],
            "email": row[2],
            "first_name": row[3],
            "last_name": row[4],
            "created_at": row[5] if row[5] else datetime.now(),
            "photos": [],
            "users_posts": []
        }
    
    if row[6] and row[6] not in [p.get("photo_id") for p in users_dict[user_id]["photos"]]:
        users_dict[user_id]["photos"].append({
            "photo_id": row[6],
            "url": row[7],
            "created_at": row[8] if row[8] else datetime.now()
        })
    
    if row[9] and row[9] not in [p.get("post_id") for p in users_dict[user_id]["users_posts"]]:
        users_dict[user_id]["users_posts"].append({
            "post_id": row[9],
            "text": row[10],
            "date": row[11] if row[11] else datetime.now(),
            "images": row[12]
        })

if users_dict:
    db.users.insert_many(list(users_dict.values()))
    print(f"   Загружено {len(users_dict)} пользователей")

print("Загрузка дружбы")

source_cursor.execute("""
    SELECT user_id, friend_id, status, created_at, updated_at
    FROM friends
""")

friends_list = []
for row in source_cursor:
    friends_list.append({
        "user_id": row[0],
        "friend_id": row[1],
        "status": row[2],         
        "created_at": row[3] if row[3] else datetime.now(),
        "updated_at": row[4] if row[4] else datetime.now()
    })

if friends_list:
    db.friends.insert_many(friends_list)
    print(f"   Загружено {len(friends_list)} записей о дружбе")
print("загрузка групп")
source_cursor.execute("SELECT id, name FROM group_category")
categories = {}
for row in source_cursor:
    categories[row[0]] = row[1]
source_cursor.execute("""
    SELECT 
        g.id, g.name, g.description, g.date_of_creation, g.created_by, g.group_category_id,
        gp.id as post_id, gp.user_id as post_user_id, gp.text as post_text, 
        gp.date as post_date, gp.images as post_images
    FROM groups g
    LEFT JOIN group_posts gp ON g.id = gp.group_id
    ORDER BY g.id
""")

groups_dict = {}
for row in source_cursor:
    group_id = row[0]
    

    groups_dict[group_id] = {
        "_id": group_id,
        "group_id": group_id,
        "name": row[1],
        "description": row[2],
        "date_of_creation": row[3] if row[3] else datetime.now(),
        "created_by": row[4],
        "groups_category": {
            "category_id": row[5],
            "name": categories.get(row[5], "Unknown")
        },
        "groups_posts": []
    }
    
    if row[6]:
        groups_dict[group_id]["groups_posts"].append({
            "post_id": row[6],
            "user_id": row[7],
            "text": row[8],
            "date": row[9] if row[9] else datetime.now(),
            "images": row[10]
        })

if groups_dict:
    db.groups.insert_many(list(groups_dict.values()))
    print(f"   Загружено {len(groups_dict)} групп")

print("\n4. загрузка видео")

source_cursor.execute("SELECT id, name FROM video_category")
video_categories = {}
for row in source_cursor:
    video_categories[row[0]] = row[1]

source_cursor.execute("""
    SELECT id, name, duration, url, category_id, user_id
    FROM videos
""")

videos_list = []
for row in source_cursor:
    videos_list.append({
        "_id": row[0],
        "video_id": row[0],
        "name": row[1] if row[1] else "без названия",
        "duration": row[2] if row[2] else 0,
        "url": row[3],
        "user_id": row[5],
        "video_category": {
            "category_id": row[4],
            "name": video_categories.get(row[4], "Unknown")
        }
    })

if videos_list:
    db.videos.insert_many(videos_list)
    print(f"   Загружено {len(videos_list)} видео")
print("\n5. Перенос лайков...")

source_cursor.execute("""
    SELECT user_id, photo_id, created_at
    FROM likes
""")

likes_list = []
for row in source_cursor:
    likes_list.append({
        "user_id": row[0],
        "photo_id": row[1],
        "like_at": row[2] if row[2] else datetime.now()
    })

if likes_list:
    db.likes.insert_many(likes_list)
    print(f"   Загружено {len(likes_list)} лайков")

print("\n6. загрузка сообщений")

source_cursor.execute("""
    SELECT 
        sender_id, receiver_id, text, timestamp
    FROM messages
    ORDER BY 
        CASE WHEN sender_id < receiver_id 
             THEN CAST(sender_id AS VARCHAR) + '_' + CAST(receiver_id AS VARCHAR)
             ELSE CAST(receiver_id AS VARCHAR) + '_' + CAST(sender_id AS VARCHAR)
        END,
        timestamp
""")

conversations = {}
for row in source_cursor:
    user1 = row[0]
    user2 = row[1]
    
    # Сортируем ID для единого conversation_id
    conv_id = f"{min(user1, user2)}_{max(user1, user2)}"
    
    if conv_id not in conversations:
        conversations[conv_id] = []
    
    conversations[conv_id].append({
        "sender_id": row[0],
        "receiver_id": row[1],
        "text": row[2],
        "timestamp": row[3] if row[3] else datetime.now(),
        "is_read": False
    })

BUCKET_SIZE = 50
buckets = []

for conv_id, messages in conversations.items():
    user_ids = conv_id.split('_')
    user1_id = int(user_ids[0])
    user2_id = int(user_ids[1])
    
    # Разбиваем на бакеты
    for i in range(0, len(messages), BUCKET_SIZE):
        bucket_messages = messages[i:i + BUCKET_SIZE]
        
        bucket = {
            "conversation_id": conv_id,
            "bucket_id": i // BUCKET_SIZE + 1,
            "user1_id": user1_id,
            "user2_id": user2_id,
            "bucket_start": bucket_messages[0]["timestamp"],
            "bucket_end": bucket_messages[-1]["timestamp"],
            "messages": bucket_messages,
            "messages_count": len(bucket_messages),
            "last_message_at": bucket_messages[-1]["timestamp"]
        }
        buckets.append(bucket)

if buckets:
    db.message_buckets.insert_many(buckets)
    print(f"   Загружено {len(buckets)} бакетов сообщений")
source_conn.close()
mongo_client.close()
print("ПЕРЕНОС ДАННЫХ УСПЕШНО ЗАВЕРШЕН!")