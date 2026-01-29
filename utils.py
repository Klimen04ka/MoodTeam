import asyncio
import discord
from datetime import datetime, timezone, timedelta

def get_moscow_time():
    """Возвращает московское время в формате (время, дата)"""
    msk_time = datetime.now(timezone.utc) + timedelta(hours=3)
    return msk_time.strftime('%H:%M:%S'), msk_time.strftime('%d.%m.%Y')

async def safe_get_member(guild, user_id):
    """
    Безопасное получение Member объекта с принудительным fetch
    Возвращает Member или None
    """
    try:
        # Пробуем fetch для получения актуальных данных
        member = await guild.fetch_member(user_id)
        return member
    except discord.NotFound:
        # Пользователь не на сервере
        return None
    except discord.HTTPException:
        # Проблема с API, пробуем из кеша
        try:
            member = guild.get_member(user_id)
            return member
        except:
            return None
    except:
        # Любая другая ошибка - пробуем кеш
        try:
            member = guild.get_member(user_id)
            return member
        except:
            return None

async def format_user_safe(user_obj, guild=None):
    """
    МАКСИМАЛЬНО безопасное форматирование пользователя
    Всегда возвращает корректное упоминание и имя
    Улучшено для работы с пользователями вне кеша
    """
    try:
        # Если передан ID вместо объекта
        if isinstance(user_obj, int):
            if guild:
                member = await safe_get_member(guild, user_obj)
                if member:
                    # Используем профильный ник (name или global_name), а не серверный (display_name)
                    username = member.name or (member.global_name if hasattr(member, 'global_name') else None) or f"ID: {user_obj}"
                    return f"{member.mention} (`{username}`)"
            # Если не удалось получить member, пробуем получить User через бота
            try:
                if hasattr(guild, '_state') and guild._state:
                    user = await guild._state.http.get_user(user_obj)
                    if user:
                        username = user.get('username', f"ID: {user_obj}")
                        return f"<@{user_obj}> (`{username}`)"
            except:
                pass
            return f"<@{user_obj}> (`ID: {user_obj}`)"
        
        # Если это Member или User объект
        if hasattr(user_obj, 'id'):
            user_id = user_obj.id
            
            # Пробуем получить актуальные данные с сервера
            if guild:
                fresh_member = await safe_get_member(guild, user_id)
                if fresh_member:
                    # Используем профильный ник (name или global_name), а не серверный (display_name)
                    username = fresh_member.name or (fresh_member.global_name if hasattr(fresh_member, 'global_name') else None) or f"ID: {user_id}"
                    return f"{fresh_member.mention} (`{username}`)"
            
            # Используем данные из переданного объекта
            if hasattr(user_obj, 'mention'):
                # Используем профильный ник (name или global_name), а не серверный (display_name)
                username = None
                if hasattr(user_obj, 'name') and user_obj.name:
                    username = user_obj.name
                elif hasattr(user_obj, 'global_name') and user_obj.global_name:
                    username = user_obj.global_name
                
                if username:
                    return f"{user_obj.mention} (`{username}`)"
                else:
                    return f"{user_obj.mention} (`ID: {user_id}`)"
            
            # Fallback на ID
            return f"<@{user_id}> (`ID: {user_id}`)"
        
        return "Неизвестный пользователь"
    except Exception as e:
        try:
            if hasattr(user_obj, 'id'):
                return f"<@{user_obj.id}> (`ID: {user_obj.id}`)"
        except:
            pass
        return "Неизвестный пользователь"

async def get_audit_user(guild, action, target_id, delay=0.8):
    """
    Безопасное получение пользователя из audit logs с retry логикой и принудительным fetch
    Улучшено для более надежного получения информации о пользователе
    """
    if delay > 0:
        await asyncio.sleep(delay)
    
    try:
        async for entry in guild.audit_logs(limit=10, action=action):
            if hasattr(entry, 'target') and entry.target and hasattr(entry.target, 'id') and entry.target.id == target_id:
                # Принудительно пытаемся получить полную информацию о пользователе
                if hasattr(entry, 'user') and entry.user:
                    user_formatted = await format_user_safe(entry.user, guild)
                    return user_formatted
        return "Неизвестно"
    except discord.Forbidden:
        return "Недостаточно прав для просмотра логов"
    except Exception as e:
        return "Неизвестно"

def check_tags_validity(member):
    """
    Проверяет наличие тегов в нике и соответствующих ролей
    Возвращает: (список_невалидных_тегов, обновленный_ник)
    """
    from config import Config
    
    if not member.nick and not member.display_name:
        return [], None
    
    current_nick = member.nick or member.display_name
    invalid_tags = []
    member_role_ids = {role.id for role in member.roles}
    
    # Проверяем каждый тег
    for tag, required_role_ids in Config.TAG_ROLES.items():
        if tag in current_nick:
            # Проверяем, есть ли хотя бы одна из требуемых ролей
            has_required_role = any(role_id in member_role_ids for role_id in required_role_ids)
            
            if not has_required_role:
                invalid_tags.append(tag)
    
    # Если есть невалидные теги, удаляем их из ника
    if invalid_tags:
        new_nick = current_nick
        for tag in invalid_tags:
            new_nick = new_nick.replace(tag, "").strip()
        # Очищаем лишние пробелы
        new_nick = " ".join(new_nick.split())
        return invalid_tags, new_nick
    
    return [], None

