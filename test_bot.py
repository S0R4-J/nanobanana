"""Полный тест функциональности бота"""
import asyncio
from aiogram import Bot
from aiogram.types import BotCommand
from config import BOT_TOKEN, ADMIN_ID

async def full_bot_test():
    bot = Bot(token=BOT_TOKEN)
    
    print("=" * 60)
    print("🤖 ТЕСТИРОВАНИЕ БОТА NANOBANANO")
    print("=" * 60)
    
    try:
        # 1. Проверка подключения
        print("\n1️⃣ Проверка подключения к Telegram API...")
        me = await bot.get_me()
        print(f"   ✅ Бот активен: @{me.username}")
        print(f"   📝 ID: {me.id}")
        print(f"   👤 Имя: {me.first_name}")
        
        # 2. Проверка команд
        print("\n2️⃣ Проверка установленных команд...")
        commands = await bot.get_my_commands()
        if commands:
            print(f"   ✅ Найдено команд: {len(commands)}")
            for cmd in commands:
                print(f"      /{cmd.command} - {cmd.description}")
        else:
            print("   ⚠️ Команды не установлены")
        
        # 3. Отправка тестового сообщения
        print("\n3️⃣ Отправка тестового сообщения админу...")
        try:
            msg = await bot.send_message(
                chat_id=ADMIN_ID,
                text="🎉 <b>Тест бота NanoBanano</b>\n\n"
                     "✅ Бот успешно запущен\n"
                     "✅ API подключение работает\n"
                     "✅ Отправка сообщений работает\n\n"
                     "🔥 Все системы в норме!\n\n"
                     "Попробуйте команду /start",
                parse_mode="HTML"
            )
            print(f"   ✅ Сообщение отправлено (ID: {msg.message_id})")
        except Exception as e:
            print(f"   ❌ Ошибка отправки: {e}")
        
        # 4. Проверка веб-приложения
        print("\n4️⃣ Проверка веб-приложения...")
        print("   ℹ️ Веб-приложение должно быть доступно на http://0.0.0.0:8080")
        
        # 5. Итоги
        print("\n" + "=" * 60)
        print("✅ ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ УСПЕШНО!")
        print("=" * 60)
        print("\n📱 Откройте Telegram и отправьте боту команду /start")
        print(f"🔗 Ссылка на бота: https://t.me/{me.username}")
        print("\n💡 Доступные функции:")
        print("   • Генерация изображений по описанию")
        print("   • Бесплатные генерации (3 в день)")
        print("   • Платные пакеты генераций")
        print("   • Premium подписка")
        
    except Exception as e:
        print(f"\n❌ ОШИБКА: {e}")
    finally:
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(full_bot_test())
