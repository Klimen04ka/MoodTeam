import asyncio
import discord
from discord.ext import tasks
from config import Config
from logging_system import log_processor, send_log, send_webhook_log
from utils import check_tags_validity, format_user_safe

async def setup_tasks(bot):
    """Настройка периодических задач"""
    
    # Запускаем log_processor как фоновую задачу
    asyncio.create_task(log_processor(bot))
    
    @tasks.loop(hours=2)
    async def auto_tag_check():
        """
        Автоматическая проверка и исправление тегов каждые 2 часа
        """
        try:
            guild = bot.get_guild(Config.MAIN_SERVER_ID)
            if not guild:
                return
            
            await send_webhook_log(
                f"🔥 **Начата автоматическая проверка тегов**\n"
                f"Проверка всех участников сервера...",
                color=0x3498db
            )
            
            checked = 0
            fixed = 0
            
            for member in guild.members:
                if not member.bot:
                    checked += 1
                    invalid_tags, new_nick = check_tags_validity(member)
                    
                    if invalid_tags:
                        try:
                            old_nick = member.nick or member.display_name
                            await member.edit(nick=new_nick if new_nick else None)
                            fixed += 1
                            
                            # Отправляем лог в канал
                            user_info = await format_user_safe(member, guild)
                            log_text = f"## **Автоматическая проверка: удалены невалидные теги**\nПользователь: {user_info}\nБыло: `{old_nick}`\nСтало: `{new_nick or member.name}`\nУдалённые теги: `{', '.join(invalid_tags)}`"
                            await send_log("nicks", log_text, footer_id=member.id)
                            
                            await asyncio.sleep(0.5)
                        except discord.Forbidden:
                            pass
                        except Exception as e:
                            pass
            
            # Итоговый лог
            await send_webhook_log(
                f"✅ **Автоматическая проверка завершена**\n"
                f"Проверено: **{checked}** участников\n"
                f"Исправлено: **{fixed}** ников",
                color=0x2ecc71
            )
            
        except Exception as e:
            await send_webhook_log(
                f"❌ **Ошибка в автоматической проверке**\n"
                f"Ошибка: {str(e)}",
                color=0xe74c3c
            )
    
    # Запускаем автоматическую проверку тегов
    if not auto_tag_check.is_running():
        auto_tag_check.start()
    
    return auto_tag_check

