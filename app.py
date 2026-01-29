"""
Discord Bot - MoodTeam
Модульная структура для удобного расширения функционала
"""

import asyncio
import discord
from discord.ext import commands
from commands import tags
from config import Config
from events import channel_events, member_events, message_events, user_events, voice_events
from tasks import setup_tasks

# Создаём бота
intents = discord.Intents.all()
bot = commands.Bot(command_prefix='!', intents=intents)

@bot.event
async def on_ready():
    """Обработчик готовности бота"""
    print(f'🔄 Инициализация бота {bot.user}...')
    
    # Настраиваем все события
    await channel_events.setup_channel_events(bot)
    await member_events.setup_member_events(bot)
    await message_events.setup_message_events(bot)
    await voice_events.setup_voice_events(bot)
    await user_events.setup_user_events(bot)
    
    # Настраиваем команды
    await tags.setup_tags_commands(bot)
    
    # Настраиваем периодические задачи
    auto_tag_check_task = await setup_tasks(bot)
    
    # Синхронизация slash команд с retry
    max_retries = 3
    for attempt in range(max_retries):
        try:
            synced = await bot.tree.sync()
            print(f'✅ Синхронизировано {len(synced)} slash команд')
            break
        except Exception as e:
            if attempt < max_retries - 1:
                wait_time = (attempt + 1) * 5  # 5, 10, 15 секунд
                print(f'⚠️ Ошибка синхронизации команд (попытка {attempt + 1}/{max_retries}): {e}')
                print(f'   Повторная попытка через {wait_time} секунд...')
                await asyncio.sleep(wait_time)
            else:
                print(f'❌ Не удалось синхронизировать команды после {max_retries} попыток: {e}')
                print(f'   Команда /btags будет доступна после перезапуска бота')
    
    print(f'✅ Бот {bot.user} запущен и готов к работе!')

# Проверка наличия токена перед запуском
if not Config.TOKEN:
    print("❌ ОШИБКА: Токен бота не найден!")
    print("   Создайте файл .env в корне проекта и добавьте:")
    print("   DISCORD_TOKEN=your_bot_token_here")
    exit(1)

# Запуск бота
if __name__ == "__main__":
    bot.run(Config.TOKEN)

