import pyodbc


SERVER = '.\\SQLEXPRESS' 
DATABASE = 'DWH'  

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
        user_id bigint not null
        ) """
        cursor.execute(user_dimension_query)
        print("Измерения юзеров готов")

        photo_dimension_query="""create table photo_dimension(
        id bigint identity(1, 1) primary key,
        photo_id bigint,
        url varchar(500) not null
        )"""
        cursor.execute(photo_dimension_query)
        print("Измерения фото готово")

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
        print("факты о  лайках готовы")

        registration_facts_query="""create table registration_facts(
        reg_key bigint identity(1,1) primary key,
        reg_count int not null,
        user_dimension bigint not null,
        date_dimension bigint not null,
        foreign key (user_dimension) references user_dimension(id) on delete no action,
        foreign key (date_dimension) references date_dimension(id) on delete no action
        )"""
        cursor.execute(registration_facts_query)
        print("факты о регистрации готовы")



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