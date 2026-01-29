import discord
from config import Config
from logging_system import send_log
from utils import format_user_safe

async def setup_voice_events(bot):
    """Настройка обработчиков событий голосовых каналов"""
    
    @bot.event
    async def on_voice_state_update(member, before, after):
        """Обработка изменений голосового состояния"""
        if member.guild.id != Config.MAIN_SERVER_ID:
            return
        
        user_info = await format_user_safe(member, member.guild)
        
        # Обработка подключения/отключения/переключения
        if not before.channel:
            emoji, title, chan = Config.EMOJI_JOIN, "Подключился к голосовому каналу", after.channel
        elif not after.channel:
            emoji, title, chan = Config.EMOJI_LEAVE, "Отключился от голосового канала", before.channel
        else:
            emoji, title, chan = Config.EMOJI_MOVE, "Переключился в голосовой канал", after.channel
        
        voice_info = []
        voice_info.append(f"**Пользователь:** {user_info}")
        voice_info.append(f"**Канал:** {chan.mention}")
        
        # Логирование статуса канала (если подключился к каналу или переключился)
        if after.channel and isinstance(after.channel, discord.VoiceChannel):
            try:
                # Статус канала доступен через channel.status (новое API Discord)
                # Нужно получить актуальный канал через fetch
                channel = await member.guild.fetch_channel(after.channel.id)
                if hasattr(channel, 'status') and channel.status:
                    voice_info.append(f"**Статус канала:** `{channel.status}`")
            except:
                # Если не удалось получить статус, пробуем напрямую
                try:
                    if hasattr(after.channel, 'status') and after.channel.status:
                        voice_info.append(f"**Статус канала:** `{after.channel.status}`")
                except:
                    pass
        
        info_text = "\n".join(voice_info)
        text = f"## {emoji} **{title}**\n{info_text}"
        await send_log("voice", text, footer_id=member.id)

