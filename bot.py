from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from database import BirthdayDatabase
from models import Birthday
from config import config
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from loguru import logger
import asyncio
import re
from datetime import datetime


class BirthdayBot:
    def __init__(self):
        self.bot = Bot(token=config.bot_token)
        self.dp = Dispatcher()
        self.db = BirthdayDatabase()
        self.scheduler = AsyncIOScheduler(timezone=config.timezone)
        
        self.setup_handlers()
        self.setup_scheduler()

    def setup_handlers(self):
        """Setup bot command handlers"""
        self.dp.message(Command("start"))(self.start_handler)
        self.dp.message(Command("add"))(self.add_handler)
        self.dp.message(Command("list"))(self.list_handler)
        self.dp.message(Command("delete"))(self.delete_handler)
        self.dp.message(Command("edit"))(self.edit_handler)

    def setup_scheduler(self):
        """Setup scheduler for daily birthday checks"""
        self.scheduler.add_job(
            self.check_and_notify_birthdays,
            "cron",
            hour=9,  # Default time, can be changed via config
            minute=0,
            id="daily_birthday_check"
        )

    async def start_handler(self, message: types.Message):
        """Handle /start command"""
        welcome_text = (
            "🎉 <b>Добро пожаловать в Birthday Bot!</b>\n\n"
            "Я помогу вам не забыть о днях рождениях ваших друзей и коллег.\n\n"
            "<b>Доступные команды:</b>\n"
            "/add - Добавить день рождения\n"
            "/list - Показать все дни рождения в этом чате\n"
            "/delete - Удалить день рождения\n"
            "/edit - Редактировать день рождения\n\n"
            "Для получения справки по конкретной команде используйте /add, /delete или /edit без параметров."
        )
        await message.answer(welcome_text, parse_mode="HTML")

    async def add_handler(self, message: types.Message):
        """Handle /add command"""
        args = message.text.split(maxsplit=2)
        
        if len(args) != 3:
            help_text = (
                "📅 <b>Добавление дня рождения</b>\n\n"
                "Использование: <code>/add Фамилия Имя ГГГГ-ММ-ДД</code>\n\n"
                "Пример: <code>/add Иванов Иван 1995-04-12</code>"
            )
            await message.answer(help_text, parse_mode="HTML")
            return

        full_name = args[1]
        birth_date = args[2]

        # Validate date format
        try:
            datetime.strptime(birth_date, '%Y-%m-%d')
        except ValueError:
            await message.answer("❌ Неверный формат даты. Используйте формат ГГГГ-ММ-ДД (например, 1995-04-12)")
            return

        # Check if birthday already exists
        if self.db.birthday_exists(full_name, birth_date, message.chat.id):
            await message.answer("❌ Такой день рождения уже существует в этом чате!")
            return

        # Add birthday to database
        birthday_id = self.db.add_birthday(full_name, birth_date, message.chat.id)
        
        if birthday_id:
            await message.answer(f"✅ День рождения <b>{full_name}</b> ({birth_date}) успешно добавлен!")
        else:
            await message.answer("❌ Ошибка при добавлении дня рождения. Попробуйте еще раз.")

    async def list_handler(self, message: types.Message):
        """Handle /list command"""
        birthdays = self.db.get_birthdays_by_chat_id(message.chat.id)
        
        if not birthdays:
            await message.answer("📋 В этом чате пока нет дней рождения.")
            return

        # Sort by date (month-day)
        sorted_birthdays = sorted(birthdays, key=lambda x: x.birth_date[5:])  # Extract MM-DD

        response = f"📋 <b>Дни рождения в этом чате ({len(birthdays)}):</b>\n\n"
        
        for i, birthday in enumerate(sorted_birthdays, 1):
            status = "🟢" if birthday.active else "🔴"
            response += f"{i}. {status} <b>{birthday.full_name}</b> - {birthday.birth_date} (ID: {birthday.id})\n"
        
        await message.answer(response, parse_mode="HTML")

    async def delete_handler(self, message: types.Message):
        """Handle /delete command"""
        args = message.text.split(maxsplit=1)
        
        if len(args) != 2:
            help_text = (
                "🗑 <b>Удаление дня рождения</b>\n\n"
                "Использование: <code>/delete ID</code>\n\n"
                "Чтобы узнать ID, используйте команду <code>/list</code>"
            )
            await message.answer(help_text, parse_mode="HTML")
            return

        birthday_id = args[1].strip()

        # Check if birthday exists and belongs to this chat
        birthday = self.db.get_birthday_by_id(birthday_id)
        if not birthday:
            await message.answer("❌ День рождения с таким ID не найден.")
            return

        if birthday.chat_id != message.chat.id:
            await message.answer("❌ Вы можете удалять только дни рождения из этого чата.")
            return

        # Delete birthday
        if self.db.delete_birthday(birthday_id):
            await message.answer(f"✅ День рождения <b>{birthday.full_name}</b> успешно удален!")
        else:
            await message.answer("❌ Ошибка при удалении дня рождения. Попробуйте еще раз.")

    async def edit_handler(self, message: types.Message):
        """Handle /edit command"""
        args = message.text.split(maxsplit=3)
        
        if len(args) < 2:
            help_text = (
                "✏️ <b>Редактирование дня рождения</b>\n\n"
                "Использование: <code>/edit ID новое_имя новая_дата</code>\n\n"
                "Пример: <code>/edit abc123def456 Иванов Петр 1990-05-15</code>\n\n"
                "Чтобы узнать ID, используйте команду <code>/list</code>\n\n"
                "Если нужно изменить только имя или только дату, укажите прочерк (-) для неизменяемого поля."
            )
            await message.answer(help_text, parse_mode="HTML")
            return

        if len(args) < 4:
            await message.answer("❌ Недостаточно аргументов. Используйте: /edit ID новое_имя новая_дата")
            return

        birthday_id = args[1].strip()
        new_full_name = args[2].strip() if args[2].strip() != '-' else None
        new_birth_date = args[3].strip() if args[3].strip() != '-' else None

        # Check if birthday exists and belongs to this chat
        birthday = self.db.get_birthday_by_id(birthday_id)
        if not birthday:
            await message.answer("❌ День рождения с таким ID не найден.")
            return

        if birthday.chat_id != message.chat.id:
            await message.answer("❌ Вы можете редактировать только дни рождения из этого чата.")
            return

        # Validate new date if provided
        if new_birth_date:
            try:
                datetime.strptime(new_birth_date, '%Y-%m-%d')
            except ValueError:
                await message.answer("❌ Неверный формат даты. Используйте формат ГГГГ-ММ-ДД (например, 1995-04-12)")
                return

        # Prepare update data
        update_data = {}
        if new_full_name:
            update_data['full_name'] = new_full_name
        if new_birth_date:
            update_data['birth_date'] = new_birth_date

        # Update birthday
        if not update_data:
            await message.answer("❌ Не указаны данные для обновления.")
            return

        if self.db.update_birthday(birthday_id, **update_data):
            updated_birthday = self.db.get_birthday_by_id(birthday_id)
            await message.answer(
                f"✅ День рождения <b>{updated_birthday.full_name}</b> ({updated_birthday.birth_date}) успешно обновлен!"
            )
        else:
            await message.answer("❌ Ошибка при обновлении дня рождения. Попробуйте еще раз.")

    async def check_and_notify_birthdays(self):
        """Check for today's birthdays and send notifications"""
        logger.info("Checking for today's birthdays...")
        
        todays_birthdays = self.db.get_todays_birthdays()
        
        if not todays_birthdays:
            logger.info("No birthdays today.")
            return

        logger.info(f"Found {len(todays_birthdays)} birthdays today")

        for birthday in todays_birthdays:
            try:
                notification_message = (
                    f"🎉 <b>Сегодня день рождения у {birthday.full_name}!</b>\n\n"
                    f"Не забудьте поздравить! 🎂"
                )
                
                await self.bot.send_message(
                    chat_id=birthday.chat_id,
                    text=notification_message,
                    parse_mode="HTML"
                )
                
                logger.info(f"Birthday notification sent for {birthday.full_name} to chat {birthday.chat_id}")
                
            except Exception as e:
                logger.error(f"Error sending birthday notification for {birthday.full_name}: {e}")

    async def run(self):
        """Start the bot"""
        logger.info("Starting Birthday Bot...")
        
        # Start scheduler
        self.scheduler.start()
        logger.info("Scheduler started")
        
        # Start polling
        await self.bot.delete_webhook(drop_pending_updates=True)
        logger.info("Bot started polling...")
        await self.dp.start_polling(self.bot)


async def main():
    bot_instance = BirthdayBot()
    await bot_instance.run()


if __name__ == "__main__":
    asyncio.run(main())