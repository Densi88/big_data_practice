import pyodbc


SERVER = '.\\SQLEXPRESS' 
DATABASE = 'SocialNetworkDB2'  

my_db = f'DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={SERVER};DATABASE=master;Trusted_Connection=yes;'

def connecting(db_string=my_db):
    try:
        connection = pyodbc.connect(db_string, autocommit=True)
        cursor = connection.cursor()
        return cursor
    except Exception as e:
        print(f" Ошибка подключения: {e}")
        exit(1)

def creating():
    cursor = connecting()
    try:
        cursor.execute(f"SELECT name FROM sys.databases WHERE name = '{DATABASE}'")
        if cursor.fetchone():
            print(f"База данных {DATABASE} уже существует. Удаляем...")
            cursor.execute(f"DROP DATABASE {DATABASE}")
        cursor.execute(f"CREATE DATABASE {DATABASE}")
        print(f" База данных {DATABASE} создана")
        cursor.close()
    except Exception as e:
        print(f"Ошибка при создании БД: {e}")
        exit(1)

def create_tables():

    db_connection_string = f'DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={SERVER};DATABASE={DATABASE};Trusted_connection=yes;'
    cursor = connecting(db_connection_string)
    
    print("Начинаем создание таблиц")
    
    try:
        
        users_query = """CREATE TABLE users(
            id BIGINT IDENTITY(1,1) PRIMARY KEY,
            username VARCHAR(50) NOT NULL UNIQUE,
            email VARCHAR(150) NOT NULL UNIQUE,
            created_at DATETIME2 DEFAULT GETDATE(),
            avatar_url varchar(1000),
            first_name varchar(100),
            last_name varchar(100)
        )"""
        cursor.execute(users_query)
        print("users создана")
        
        video_category_query = """CREATE TABLE video_category(
            id INT IDENTITY(1,1) PRIMARY KEY,
            name VARCHAR(100) NOT NULL UNIQUE
        )"""
        cursor.execute(video_category_query)
        print("video_category создана")
        
        group_category_query = """CREATE TABLE group_category(
            id INT IDENTITY(1,1) PRIMARY KEY,
            name VARCHAR(100) NOT NULL UNIQUE
        )"""
        cursor.execute(group_category_query)
        print(" group_category создана")
        
        photos_query = """CREATE TABLE photos(
            id BIGINT IDENTITY(1,1) PRIMARY KEY,
            timestamp DATETIME2 DEFAULT GETDATE(),
            image VARCHAR(500) NOT NULL,
            user_id BIGINT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
        )"""
        cursor.execute(photos_query)
        print("photos создана")
        
        messages_query = """CREATE TABLE messages(
            id BIGINT IDENTITY(1,1) PRIMARY KEY,
            text VARCHAR(8000),
            sender_id BIGINT NOT NULL,
            receiver_id BIGINT NOT NULL,
            timestamp DATETIME2 DEFAULT GETDATE(),
            FOREIGN KEY (sender_id) REFERENCES users(id) ON DELETE NO ACTION,
            FOREIGN KEY (receiver_id) REFERENCES users(id) ON DELETE NO ACTION
        )"""
        cursor.execute(messages_query)
        print("messages создана")
        
        
        friends_query = """CREATE TABLE friends(
            id BIGINT IDENTITY(1,1)PRIMARY KEY,
            user_id BIGINT NOT NULL,
            friend_id BIGINT NOT NULL,
            status VARCHAR(20) DEFAULT 'pending',
            created_at DATETIME2 DEFAULT GETDATE(),
            updated_at DATETIME2,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (friend_id) REFERENCES users(id),
            CONSTRAINT UQ_friends_pair UNIQUE (user_id, friend_id)
        )"""
        cursor.execute(friends_query)
        print("friends создана")

        
        groups_query = """CREATE TABLE groups(
            id BIGINT IDENTITY(1,1) PRIMARY KEY,
            name VARCHAR(1000) NOT NULL,
            description TEXT,
            date_of_creation DATETIME2 DEFAULT GETDATE(),
            group_category_id INT,
            created_by BIGINT NOT NULL,
            FOREIGN KEY (group_category_id) REFERENCES group_category(id) ON DELETE SET NULL,
            FOREIGN KEY (created_by) REFERENCES users(id)
        )"""
        cursor.execute(groups_query)
        print("groups создана")
        
        videos_query = """CREATE TABLE videos(
            id BIGINT IDENTITY(1,1) PRIMARY KEY,
            name VARCHAR(1000) DEFAULT 'без названия',
            duration INT,  -- длительность в секундах
            url VARCHAR(1000) NOT NULL,
            category_id INT,
            user_id BIGINT NOT NULL,
            FOREIGN KEY(category_id) REFERENCES video_category(id) ON DELETE SET NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )"""
        cursor.execute(videos_query)
        print("videos создана")
        
        users_post_query = """CREATE TABLE user_posts(
            id BIGINT IDENTITY(1,1) PRIMARY KEY,
            date DATETIME2 DEFAULT GETDATE(),
            text VARCHAR(8000),
            user_id BIGINT NOT NULL,
            images VARCHAR(1000),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )"""
        cursor.execute(users_post_query)
        print("user_posts создана")
        
        groups_posts_query = """CREATE TABLE group_posts(
            id INT IDENTITY(1,1) PRIMARY KEY,
            date DATETIME2 DEFAULT GETDATE(),
            text VARCHAR(8000),
            group_id BIGINT NOT NULL,
            user_id BIGINT NOT NULL,
            images VARCHAR(1000),
            FOREIGN KEY (group_id) REFERENCES groups(id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )"""
        cursor.execute(groups_posts_query)
        print("group_posts создана")
        
        
        likes_query = """CREATE TABLE likes(
            id BIGINT IDENTITY(1,1) PRIMARY KEY,
            photo_id BIGINT NOT NULL,
            user_id BIGINT NOT NULL,
            created_at DATETIME2 DEFAULT GETDATE(),
            Foreign key (photo_id) references photos(id) on delete cascade, 
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE no action,
            CONSTRAINT UQ_likes UNIQUE (user_id, photo_id)
        )"""
        cursor.execute(likes_query)
        print("likes создана")

        date_dimension_query="""create table date_dimension(
        id bigint identity(1, 1) primary key,
        full_date date not null,
        year int not null,
        month int not null
        )"""
        cursor.execute(date_dimension_query)
        print("Таблица измерений даты создана")

        user_dimension_query="""create table user_dimension(
        id bigint identity(1,1) primary key,
        username varchar(50) not null,
        email varchar(150) not null,
        user_id bigint not null,
        foreign key (user_id) references users(id) on delete no action
        ) """
        cursor.execute(user_dimension_query)
        print()

        photo_dimension_query="""create table photo_dimension(
        id bigint identity(1, 1) primary key,
        url varchar(500) not null
        )"""
        cursor.execute(photo_dimension_query)
        print()

        likes_facts_query="""create table likes_facts(
        like_key bigint identity(1,1) primary key,
        like_count int not null,
        user_dimension bigint not null,
        photo_dimension bigint not null,
        date_dimension bigint not null,
        foreign key (user_dimension) references user_dimension(id) on delete no action,
        foreign key (photo_dimension) references photo_dimension(id) on delete no action,
        foreign key (date_dimension) references date_dimension(id) on delete no action
        )"""
        cursor.execute(likes_facts_query)
        print()

        registration_facts_query="""create table registration_facts(
        reg_key bigint identity(1,1) primary key,
        reg_count int not null,
        user_dimension bigint not null,
        date_dimension bigint not null,
        foreign key (user_dimension) references user_dimension(id) on delete no action,
        foreign key (date_dimension) references date_dimension(id) on delete no action
        )"""
        cursor.execute(registration_facts_query)
        print()



        print("\nВСЕ ТАБЛИЦЫ УСПЕШНО СОЗДАНЫ!")
        
        cursor.close()
        
    except Exception as e:
        print(f" Ошибка при создании таблиц: {e}")
        cursor.close()
        exit(1)

if __name__ == "__main__":
    print(" Начинаем развертывание базы данных...")
    creating()
    create_tables()
    print("\nБаза данных создана и готова к работе.")