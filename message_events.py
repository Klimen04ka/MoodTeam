import re
import discord
from datetime import datetime, timezone, timedelta
from config import Config
from logging_system import send_log
from utils import format_user_safe

# Регулярные выражения для проверки
BAD_WORDS_RE = re.compile('|'.join(Config.BAD_WORDS), re.IGNORECASE | re.UNICODE)
URL_RE = re.compile(r'https?://[^\s]+')

async def setup_message_events(bot):
    """Настройка обработчиков событий сообщений"""
    
    @bot.event
    async def on_message_delete(message):
        """Обработка удаления сообщения"""
        if message.author.bot or not message.guild:
            return
        
        # Используем улучшенное получение информации о пользователе
        user_info = await format_user_safe(message.author, message.guild)
        
        # Формируем информацию о сообщении
        message_info = []
        message_info.append(f"**Пользователь:** {user_info}")
        message_info.append(f"**Канал:** {message.channel.mention}")
        
        # Текст сообщения (умная обрезка для длинных сообщений)
        if message.content:
            max_length = 1000  # Максимальная длина для лога
            if len(message.content) > max_length:
                # Обрезаем по словам, чтобы не резать посередине
                truncated = message.content[:max_length]
                last_space = truncated.rfind(' ')
                if last_space > max_length * 0.8:  # Если пробел не слишком далеко
                    content_preview = truncated[:last_space] + "..."
                else:
                    content_preview = truncated + "..."
                message_info.append(f"**Текст:** ```{content_preview}```\n*Сообщение обрезано (было {len(message.content)} символов)*")
            else:
                message_info.append(f"**Текст:** ```{message.content}```")
        else:
            message_info.append(f"**Текст:** `Пустое сообщение`")
        
        # Вложения
        attachments_info = []
        images = []
        if message.attachments:
            for idx, att in enumerate(message.attachments, 1):
                size_kb = att.size / 1024
                size_mb = size_kb / 1024
                if size_mb >= 1:
                    size_str = f"{size_mb:.2f} МБ"
                else:
                    size_str = f"{size_kb:.2f} КБ"
                attachments_info.append(f"{idx}. **{att.filename}** - {size_str}")
                if att.content_type and att.content_type.startswith('image/'):
                    images.append(att.url)
        
        if attachments_info:
            message_info.append(f"**Вложения:**\n" + "\n".join(attachments_info))
        
        # Embeds
        if message.embeds:
            embed_count = len(message.embeds)
            message_info.append(f"**Embeds:** `{embed_count}`")
        
        # Stickers
        if message.stickers:
            sticker_names = [sticker.name for sticker in message.stickers]
            message_info.append(f"**Стикеры:** `{', '.join(sticker_names)}`")
        
        # Упоминания
        if message.mentions:
            mentions_count = len(message.mentions)
            message_info.append(f"**Упоминаний:** `{mentions_count}`")
        
        # Реакции
        if message.reactions:
            reactions_info = [f"{reaction.emoji} ({reaction.count})" for reaction in message.reactions]
            message_info.append(f"**Реакции:** {', '.join(reactions_info)}")
        
        info_text = "\n".join(message_info)
        text = f"## <:logfile:1463912181304135866> **Сообщение удалено**\n{info_text}"
        
        await send_log("messages", text, footer_id=message.author.id, images=images)

    @bot.event
    async def on_message_edit(before, after):
        """Обработка редактирования сообщения"""
        if before.author.bot or before.content == after.content:
            return
        
        # Используем улучшенное получение информации
        user_info = await format_user_safe(before.author, before.guild)
        
        # Формируем информацию об изменении
        edit_info = []
        edit_info.append(f"**Пользователь:** {user_info}")
        edit_info.append(f"**Канал:** {before.channel.mention}")
        
        # Старый текст (умная обрезка)
        if before.content:
            max_length = 800
            if len(before.content) > max_length:
                truncated = before.content[:max_length]
                last_space = truncated.rfind(' ')
                if last_space > max_length * 0.8:
                    old_preview = truncated[:last_space] + "..."
                else:
                    old_preview = truncated + "..."
                edit_info.append(f"**Было:** ```{old_preview}```\n*Обрезано (было {len(before.content)} символов)*")
            else:
                edit_info.append(f"**Было:** ```{before.content}```")
        else:
            edit_info.append(f"**Было:** `Пустое сообщение`")
        
        # Новый текст (умная обрезка)
        if after.content:
            max_length = 800
            if len(after.content) > max_length:
                truncated = after.content[:max_length]
                last_space = truncated.rfind(' ')
                if last_space > max_length * 0.8:
                    new_preview = truncated[:last_space] + "..."
                else:
                    new_preview = truncated + "..."
                edit_info.append(f"**Стало:** ```{new_preview}```\n*Обрезано (было {len(after.content)} символов)*")
            else:
                edit_info.append(f"**Стало:** ```{after.content}```")
        else:
            edit_info.append(f"**Стало:** `Пустое сообщение`")
        
        # Ссылка на сообщение
        edit_info.append(f"**Ссылка:** [Перейти к сообщению]({after.jump_url})")
        
        # Время редактирования
        if after.edited_at:
            edit_time = after.edited_at + timedelta(hours=3)  # МСК
            edit_time_str = edit_time.strftime('%H:%M:%S')
            edit_date_str = edit_time.strftime('%d.%m.%Y')
            edit_info.append(f"**Отредактировано:** `{edit_date_str} в {edit_time_str} МСК`")
        
        info_text = "\n".join(edit_info)
        text = f"## <:logfile:1463912181304135866> **Сообщение отредактировано**\n{info_text}"
        
        await send_log("messages", text, footer_id=before.author.id)

    @bot.event
    async def on_message(message):
        """Обработка новых сообщений (проверка на ссылки, мат, капс)"""
        if message.author.bot or not message.guild:
            return
        
        # Используем улучшенное получение информации
        user_info = await format_user_safe(message.author, message.guild)
        
        if URL_RE.search(message.content):
            text = f"## <:li1nk:1463912134193975467> **Отправлена подозрительная ссылка**\nПользователь: {user_info}\nКанал: {message.channel.mention}\nСсылка: [Перейти]({message.jump_url})\n```{message.content[:200]}```"
            await send_log("links", text, footer_id=message.author.id)
        
        match = BAD_WORDS_RE.search(message.content)
        if match:
            text = f"## <:li1nk:1463912134193975467> **Обнаружено нецензурное слово**\nПользователь: {user_info}\nТекст: [Перейти]({message.jump_url})\n```{match.group().upper()}```"
            await send_log("words", text, footer_id=message.author.id)
        
        if len(message.content.strip()) > 10 and message.content.isupper():
            text = f"## <:li1nk:1463912134193975467> **Обнаружено использование капса**\nПользователь: {user_info}\nТекст: [Перейти]({message.jump_url})\n```{message.content[:200]}```"
            await send_log("caps", text, footer_id=message.author.id)

