"""Проверка базы данных"""
import asyncio
import sqlite3
from pathlib import Path

async def check_database():
    print("=" * 60)
    print("🗄️ ПРОВЕРКА БАЗЫ ДАННЫХ")
    print("=" * 60)
    
    db_path = Path("nanobanano.db")
    
    if not db_path.exists():
        print("\n❌ База данных не найдена!")
        return
    
    print(f"\n✅ База данных найдена: {db_path}")
    print(f"📊 Размер: {db_path.stat().st_size} байт")
    
    # Подключаемся к БД
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        # Проверяем таблицы
        print("\n📋 Таблицы в базе данных:")
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        
        for table in tables:
            table_name = table[0]
            cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
            count = cursor.fetchone()[0]
            print(f"   • {table_name}: {count} записей")
        
        # Проверяем пользователей
        print("\n👥 Пользователи:")
        cursor.execute("SELECT telegram_id, username, first_name, balance, is_premium, total_generations FROM users")
        users = cursor.fetchall()
        
        if users:
            for user in users:
                tid, username, fname, balance, premium, total = user
                premium_status = "👑 Premium" if premium else "🆓 Free"
                print(f"   • ID: {tid}")
                print(f"     Имя: {fname or username or 'N/A'}")
                print(f"     Баланс: {balance} генераций")
                print(f"     Статус: {premium_status}")
                print(f"     Всего генераций: {total}")
                print()
        else:
            print("   ℹ️ Пользователей пока нет")
        
        # Проверяем генерации
        print("\n🎨 Последние генерации:")
        cursor.execute("""
            SELECT g.prompt, g.created_at, u.first_name 
            FROM generations g 
            JOIN users u ON g.user_id = u.id 
            ORDER BY g.created_at DESC 
            LIMIT 5
        """)
        generations = cursor.fetchall()
        
        if generations:
            for gen in generations:
                prompt, created, user_name = gen
                print(f"   • {user_name}: {prompt[:50]}...")
                print(f"     Дата: {created}")
        else:
            print("   ℹ️ Генераций пока нет")
        
        print("\n" + "=" * 60)
        print("✅ ПРОВЕРКА БАЗЫ ДАННЫХ ЗАВЕРШЕНА")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ Ошибка при проверке БД: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    asyncio.run(check_database())
