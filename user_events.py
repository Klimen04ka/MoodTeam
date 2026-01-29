import discord
from config import Config
from logging_system import send_log
from utils import format_user_safe

async def setup_user_events(bot):
    """Настройка обработчиков событий пользователей"""
    
    @bot.event
    async def on_user_update(before, after):
        """Обработка обновления профиля пользователя"""
        if before.display_avatar.url != after.display_avatar.url:
            # Получаем guild для более точного форматирования
            guild = bot.get_guild(Config.MAIN_SERVER_ID)
            user_info = await format_user_safe(after, guild)
            text = f"## <:profile1:1463912025129353458> **Обновление аватара пользователя**\nПользователь: {user_info}"
            await send_log("avatars", text, image=str(after.display_avatar.url), footer_id=after.id)

