import asyncio
import discord
from config import Config
from logging_system import send_log
from utils import format_user_safe, get_audit_user

async def setup_channel_events(bot):
    """Настройка обработчиков событий каналов"""
    
    @bot.event
    async def on_guild_channel_create(channel):
        """Обработка создания канала с расширенной информацией"""
        if channel.guild.id != Config.MAIN_SERVER_ID:
            return
        
        # Получаем информацию о том, кто создал канал
        await asyncio.sleep(1.0)
        mod = await get_audit_user(channel.guild, discord.AuditLogAction.channel_create, channel.id, delay=0)
        
        # Собираем детальную информацию о канале
        channel_info = []
        channel_info.append(f"**Название:** `{channel.name}`")
        channel_info.append(f"**Тип:** `{channel.type}`")
        channel_info.append(f"**ID:** `{channel.id}`")
        
        # Информация о категории
        if hasattr(channel, 'category') and channel.category:
            channel_info.append(f"**Категория:** {channel.category.mention} (`{channel.category.name}`)")
        else:
            channel_info.append(f"**Категория:** Нет")
        
        # Информация о позиции
        if hasattr(channel, 'position'):
            channel_info.append(f"**Позиция:** `{channel.position}`")
        
        # Для текстовых каналов - дополнительная информация
        if isinstance(channel, discord.TextChannel):
            channel_info.append(f"**NSFW:** {'Да' if channel.nsfw else 'Нет'}")
            channel_info.append(f"**Медленный режим:** `{channel.slowmode_delay} сек`" if channel.slowmode_delay > 0 else "**Медленный режим:** Выключен")
            if channel.topic:
                topic_preview = channel.topic[:100] + "..." if len(channel.topic) > 100 else channel.topic
                channel_info.append(f"**Тема:** `{topic_preview}`")
        
        # Для голосовых каналов
        if isinstance(channel, discord.VoiceChannel):
            channel_info.append(f"**Битрейт:** `{channel.bitrate // 1000} kbps`")
            channel_info.append(f"**Лимит пользователей:** `{channel.user_limit if channel.user_limit else 'Безлимит'}`")
            channel_info.append(f"**Регион:** `{channel.rtc_region or 'Автоматически'}`")
        
        # Информация о правах доступа (базовые)
        if channel.overwrites:
            overwrite_count = len([o for o in channel.overwrites.values() if o])
            if overwrite_count > 0:
                channel_info.append(f"**Настроек прав:** `{overwrite_count}`")
        
        # Формируем текст лога
        info_text = "\n".join(channel_info)
        text = (
            f"## <:userquestion:1463912043231842508> **Создан новый канал**\n"
            f"Канал: {channel.mention}\n"
            f"Кем создан: {mod}\n\n"
            f"**Детали канала:**\n{info_text}"
        )
        
        await send_log("channels", text, footer_id=channel.id)

    @bot.event
    async def on_guild_channel_delete(channel):
        """Обработка удаления канала"""
        if channel.guild.id != Config.MAIN_SERVER_ID:
            return
        
        mod = await get_audit_user(channel.guild, discord.AuditLogAction.channel_delete, channel.id, delay=0.8)
        text = (
            f"## <:userquestion:1463912043231842508> **Канал удален**\n"
            f"Название: `{channel.name}`\n"
            f"Тип: `{channel.type}`\n"
            f"Кем удален: {mod}"
        )
        await send_log("channels", text, footer_id=channel.id)

    @bot.event
    async def on_guild_channel_update(before, after):
        """Обработка обновления канала с расширенной информацией"""
        if after.guild.id != Config.MAIN_SERVER_ID:
            return
        
        changes = []
        
        # Изменение названия
        if before.name != after.name:
            changes.append(f"**Название:** `{before.name}` ➔ `{after.name}`")
        
        # Изменение темы (для текстовых каналов)
        if isinstance(before, discord.TextChannel) and isinstance(after, discord.TextChannel):
            if before.topic != after.topic:
                old_topic = before.topic or "Нет темы"
                new_topic = after.topic or "Нет темы"
                old_preview = old_topic[:50] + "..." if len(old_topic) > 50 else old_topic
                new_preview = new_topic[:50] + "..." if len(new_topic) > 50 else new_topic
                changes.append(f"**Тема:** `{old_preview}` ➔ `{new_preview}`")
            
            # Изменение NSFW статуса
            if before.nsfw != after.nsfw:
                changes.append(f"**NSFW:** `{'Включен' if before.nsfw else 'Выключен'}` ➔ `{'Включен' if after.nsfw else 'Выключен'}`")
            
            # Изменение медленного режима
            if before.slowmode_delay != after.slowmode_delay:
                changes.append(f"**Медленный режим:** `{before.slowmode_delay} сек` ➔ `{after.slowmode_delay} сек`")
        
        # Изменение категории
        if hasattr(before, 'category') and hasattr(after, 'category'):
            before_cat = before.category.name if before.category else "Нет категории"
            after_cat = after.category.name if after.category else "Нет категории"
            if before_cat != after_cat:
                changes.append(f"**Категория:** `{before_cat}` ➔ `{after_cat}`")
        
        # Изменение позиции
        if hasattr(before, 'position') and hasattr(after, 'position'):
            if before.position != after.position:
                changes.append(f"**Позиция:** `{before.position}` ➔ `{after.position}`")
        
        # Для голосовых каналов
        if isinstance(before, discord.VoiceChannel) and isinstance(after, discord.VoiceChannel):
            if before.bitrate != after.bitrate:
                changes.append(f"**Битрейт:** `{before.bitrate // 1000} kbps` ➔ `{after.bitrate // 1000} kbps`")
            if before.user_limit != after.user_limit:
                before_limit = before.user_limit if before.user_limit else "Безлимит"
                after_limit = after.user_limit if after.user_limit else "Безлимит"
                changes.append(f"**Лимит пользователей:** `{before_limit}` ➔ `{after_limit}`")
            if before.rtc_region != after.rtc_region:
                before_region = before.rtc_region or "Автоматически"
                after_region = after.rtc_region or "Автоматически"
                changes.append(f"**Регион:** `{before_region}` ➔ `{after_region}`")
            # Изменение статуса канала (channel status)
            before_status = getattr(before, 'status', None)
            after_status = getattr(after, 'status', None)
            if before_status != after_status:
                if after_status:
                    changes.append(f"**Статус канала:** `{before_status or 'Нет'}` ➔ `{after_status}`")
                else:
                    changes.append(f"**Статус канала:** `{before_status}` ➔ `Удален`")
        
        # Изменение прав доступа (базовая проверка)
        if len(before.overwrites) != len(after.overwrites):
            changes.append(f"**Настроек прав:** `{len(before.overwrites)}` ➔ `{len(after.overwrites)}`")
        
        if not changes:
            return

        mod = await get_audit_user(after.guild, discord.AuditLogAction.channel_update, after.id)
        
        changes_text = "\n".join(changes)
        text = (
            f"## <:userquestion:1463912043231842508> **Обновление канала**\n"
            f"Канал: {after.mention}\n"
            f"Кто изменил: {mod}\n\n"
            f"**Изменения:**\n{changes_text}"
        )
        
        await send_log("channels", text, footer_id=after.id)

