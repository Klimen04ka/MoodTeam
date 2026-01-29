import asyncio
import discord
from config import Config
from logging_system import send_log, send_webhook_log
from utils import check_tags_validity, format_user_safe, get_audit_user

# Словарь для отслеживания запланированных проверок тегов
pending_tag_checks = {}  # {user_id: asyncio.Task}

async def delayed_tag_check(member, delay_minutes=15):
    """
    Отложенная проверка тегов через указанное количество минут
    """
    user_id = member.id
    delay_seconds = delay_minutes * 60
    
    try:
        # Логируем начало ожидания в вебхук
        await send_webhook_log(
            f"⏳ **Запланирована проверка тегов**\n"
            f"Пользователь: {await format_user_safe(member, member.guild)}\n"
            f"Текущий ник: `{member.nick or member.display_name}`\n"
            f"Проверка через: **{delay_minutes} минут**",
            color=0x3498db
        )
        
        # Ждём указанное время
        await asyncio.sleep(delay_seconds)
        
        # Получаем актуальную информацию о пользователе после ожидания
        try:
            guild = member.guild
            if not guild:
                return
            
            from utils import safe_get_member
            updated_member = await safe_get_member(guild, user_id)
            if not updated_member:
                return
            
            # Проверяем теги
            invalid_tags, new_nick = check_tags_validity(updated_member)
            
            if invalid_tags:
                try:
                    old_nick = updated_member.nick or updated_member.display_name
                    await updated_member.edit(nick=new_nick if new_nick else None)
                    
                    # Получаем информацию о том, кто изменил ник
                    await asyncio.sleep(0.8)
                    moderator = await get_audit_user(guild, discord.AuditLogAction.member_update, user_id, delay=0)
                    
                    # Логируем в вебхук
                    user_info = await format_user_safe(updated_member, guild)
                    await send_webhook_log(
                        f"**Автоматически удалены невалидные теги**\n"
                        f"Пользователь: {user_info}\n"
                        f"Было: `{old_nick}`\n"
                        f"Стало: `{new_nick or updated_member.name}`\n"
                        f"Удалённые теги: `{', '.join(invalid_tags)}`\n"
                        f"Причина: Отложенная проверка после изменения ролей ({delay_minutes} мин)",
                        color=0xe74c3c
                    )
                    
                    # Отправляем лог в канал
                    log_text = f"## **Автоматическое удаление невалидных тегов**\nПользователь: {user_info}\nПричина: Отложенная проверка после изменения ролей ({delay_minutes} мин)\nБыло: `{old_nick}`\nСтало: `{new_nick or updated_member.name}`\nУдалённые теги: `{', '.join(invalid_tags)}`\nИзменено ботом автоматически"
                    await send_log("nicks", log_text, footer_id=updated_member.id)
                    
                except discord.Forbidden:
                    await send_webhook_log(
                        f"❌ **Ошибка удаления тегов**\n"
                        f"Пользователь: {await format_user_safe(updated_member, guild)}\n"
                        f"Причина: Недостаточно прав для изменения ника",
                        color=0xe74c3c
                    )
                except Exception as e:
                    await send_webhook_log(
                        f"❌ **Ошибка удаления тегов**\n"
                        f"Пользователь: {await format_user_safe(updated_member, guild)}\n"
                        f"Причина: {str(e)}",
                        color=0xe74c3c
                    )
            else:
                # Теги валидны - логируем успешную проверку
                await send_webhook_log(
                    f"✅ **Отложенная проверка завершена**\n"
                    f"Пользователь: {await format_user_safe(updated_member, guild)}\n"
                    f"Ник: `{updated_member.nick or updated_member.display_name}`\n"
                    f"Результат: Теги валидны",
                    color=0x2ecc71
                )
        
        except discord.NotFound:
            await send_webhook_log(
                f"⚠️ **Пользователь не найден**\n"
                f"ID: {user_id}\n"
                f"Возможно, покинул сервер",
                color=0x95a5a6
            )
        except Exception as e:
            await send_webhook_log(
                f"❌ **Ошибка при отложенной проверке**\n"
                f"User ID: {user_id}\n"
                f"Ошибка: {str(e)}",
                color=0xe74c3c
            )
    
    finally:
        # Удаляем задачу из словаря после завершения
        if user_id in pending_tag_checks:
            del pending_tag_checks[user_id]

async def setup_member_events(bot):
    """Настройка обработчиков событий участников"""
    
    @bot.event
    async def on_member_join(member):
        """Обработка входа участника на сервер"""
        await asyncio.sleep(1)
        
        user_info = await format_user_safe(member, member.guild)
        text = f"## <:usersilhouette:1463912202590224384> **Пользователь вошёл на сервер**\nПользователь: {user_info}"
        await send_log("joins", text, thumb=str(member.display_avatar.url), footer_id=member.id)

    @bot.event
    async def on_member_remove(member):
        """Обработка выхода участника с сервера"""
        user_info = await format_user_safe(member, member.guild)
        text = f"## <:usersilhouette:1463912202590224384> **Пользователь покинул сервер**\nПользователь: {user_info}"
        await send_log("joins", text, thumb=str(member.display_avatar.url), footer_id=member.id)

    @bot.event
    async def on_member_update(before, after):
        """Обработка обновления участника"""
        guild = after.guild
        user_info = await format_user_safe(after, guild)
        
        # ОБРАБОТКА ИЗМЕНЕНИЯ НИКА
        if before.nick != after.nick:
            # Получаем информацию о том, кто изменил ник
            await asyncio.sleep(0.8)
            moderator = await get_audit_user(guild, discord.AuditLogAction.member_update, after.id, delay=0)
            
            text = f"## <:userquestion:1463912043231842508> **Изменение никнейма пользователя**\nПользователь: {user_info}\nБыло: `{before.nick or before.name}`\nСтало: `{after.nick or after.name}`\nКем изменено: {moderator}"
            await send_log("nicks", text, footer_id=after.id)
            
            # АВТОМАТИЧЕСКАЯ ПРОВЕРКА ТЕГОВ ПРИ ИЗМЕНЕНИИ НИКА (БЕЗ ЗАДЕРЖКИ)
            await asyncio.sleep(0.5)
            invalid_tags, new_nick = check_tags_validity(after)
            if invalid_tags:
                try:
                    old_nick_before_fix = after.nick or after.display_name
                    await after.edit(nick=new_nick if new_nick else None)
                    
                    # Логируем в вебхук
                    await send_webhook_log(
                        f"**Автоматически удалены невалидные теги**\n"
                        f"Пользователь: {user_info}\n"
                        f"Было: `{old_nick_before_fix}`\n"
                        f"Стало: `{new_nick or after.name}`\n"
                        f"Удалённые теги: `{', '.join(invalid_tags)}`\n"
                        f"Причина: Изменение ника",
                        color=0xe74c3c
                    )
                    
                    # Отправляем лог в канал
                    log_text = f"## <:userquestion:1463912043231842508> **Автоматическое удаление невалидных тегов**\nПользователь: {user_info}\nБыло: `{old_nick_before_fix}`\nСтало: `{new_nick or after.name}`\nУдалённые теги: `{', '.join(invalid_tags)}`\nИзменено ботом автоматически"
                    await send_log("nicks", log_text, footer_id=after.id)
                    
                except discord.Forbidden:
                    await send_webhook_log(
                        f"❌ **Ошибка удаления тегов**\n"
                        f"Пользователь: {user_info}\n"
                        f"Причина: Недостаточно прав для изменения ника",
                        color=0xe74c3c
                    )
                except Exception as e:
                    await send_webhook_log(
                        f"❌ **Ошибка удаления тегов**\n"
                        f"Пользователь: {user_info}\n"
                        f"Причина: {str(e)}",
                        color=0xe74c3c
                    )
        
        # ОБРАБОТКА ИЗМЕНЕНИЯ РОЛЕЙ С ЗАДЕРЖКОЙ 15 МИНУТ
        if before.roles != after.roles:
            added = [r for r in after.roles if r not in before.roles and not r.is_default()]
            removed = [r for r in before.roles if r not in after.roles and not r.is_default()]
            if not (added or removed):
                return
            
            mod = await get_audit_user(after.guild, discord.AuditLogAction.member_role_update, after.id, delay=1.2)
            
            for r in added:
                await send_log("roles", f"## <:logfile:1463912181304135866> **Выдана роль**\nПользователь: {user_info}\nРоль: {r.mention}\nКем выдана: {mod}", footer_id=after.id)
            for r in removed:
                await send_log("roles", f"## <:logfile:1463912181304135866> **Снята роль**\nПользователь: {user_info}\nРоль: {r.mention}\nКем снята: {mod}", footer_id=after.id)
            
            # ОТЛОЖЕННАЯ ПРОВЕРКА ТЕГОВ (15 МИНУТ)
            user_id = after.id
            
            # Отменяем предыдущую запланированную проверку, если она есть
            if user_id in pending_tag_checks:
                old_task = pending_tag_checks[user_id]
                if not old_task.done():
                    old_task.cancel()
                    await send_webhook_log(
                        f"🔄 **Отменена предыдущая проверка**\n"
                        f"Пользователь: {user_info}\n"
                        f"Причина: Изменение ролей, запускаем новый таймер",
                        color=0x95a5a6
                    )
            
            # Создаём новую отложенную задачу
            task = asyncio.create_task(delayed_tag_check(after, delay_minutes=15))
            pending_tag_checks[user_id] = task

