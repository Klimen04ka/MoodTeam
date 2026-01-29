import asyncio
import discord
from config import Config
from logging_system import send_webhook_log
from utils import check_tags_validity, format_user_safe, get_moscow_time

class TagViolationView(discord.ui.View):
    """
    Интерактивное меню для управления нарушениями тегов
    """
    def __init__(self, violations_data, page=0):
        super().__init__(timeout=300)  # 5 минут таймаут
        self.violations_data = violations_data
        self.page = page
        self.per_page = 5
        self.max_pages = (len(violations_data) - 1) // self.per_page + 1 if violations_data else 1
        
        # Обновляем состояние кнопок
        self.update_buttons()
    
    def update_buttons(self):
        """Обновляет состояние кнопок навигации"""
        # Отключаем кнопки если нет нарушений
        if not self.violations_data:
            for child in self.children:
                child.disabled = True
            return
        
        # Кнопка "Назад"
        self.children[0].disabled = (self.page == 0)
        # Кнопка "Вперёд"
        self.children[1].disabled = (self.page >= self.max_pages - 1)
        # Кнопка "Исправить всех"
        self.children[2].disabled = False
    
    def get_embed(self):
        """Создаёт embed для текущей страницы"""
        if not self.violations_data:
            embed = discord.Embed(
                title="Нарушений не обнаружено!",
                description="Все участники используют теги в соответствии со своими ролями.",
                color=0x2ecc71
            )
            time_str, date_str = get_moscow_time()
            embed.set_footer(text=f"Проверено • {time_str} МСК | {date_str}")
            return embed
        
        start_idx = self.page * self.per_page
        end_idx = min(start_idx + self.per_page, len(self.violations_data))
        page_violations = self.violations_data[start_idx:end_idx]
        
        embed = discord.Embed(
            title="Обнаружены нарушения использования тегов",
            description=f"Найдено **{len(self.violations_data)}** участников с невалидными тегами\nСтраница {self.page + 1}/{self.max_pages}",
            color=0xe74c3c
        )
        
        for idx, violation in enumerate(page_violations, start=start_idx + 1):
            member = violation['member']
            invalid_tags = violation['invalid_tags']
            new_nick = violation['new_nick']
            
            tags_str = "`, `".join(invalid_tags)
            
            field_value = (
                f"**Пользователь:** {member.mention}\n"
                f"**Текущий ник:** `{member.nick or member.display_name}`\n"
                f"**Невалидные теги:** `{tags_str}`\n"
                f"**Новый ник:** `{new_nick or member.name}`"
            )
            
            embed.add_field(
                name=f"#{idx} • {member.name}",
                value=field_value,
                inline=False
            )
        
        time_str, date_str = get_moscow_time()
        embed.set_footer(text=f"ID роли куратора: 1385729294789120271 • {time_str} МСК | {date_str}")
        
        return embed
    
    @discord.ui.button(label="◀ Назад", style=discord.ButtonStyle.secondary, custom_id="prev_page")
    async def prev_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Переход на предыдущую страницу"""
        if self.page > 0:
            self.page -= 1
            self.update_buttons()
            await interaction.response.edit_message(embed=self.get_embed(), view=self)
        else:
            await interaction.response.defer()
    
    @discord.ui.button(label="Вперёд ▶", style=discord.ButtonStyle.secondary, custom_id="next_page")
    async def next_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Переход на следующую страницу"""
        if self.page < self.max_pages - 1:
            self.page += 1
            self.update_buttons()
            await interaction.response.edit_message(embed=self.get_embed(), view=self)
        else:
            await interaction.response.defer()
    
    @discord.ui.button(label="✅ Исправить всех", style=discord.ButtonStyle.success, custom_id="fix_all")
    async def fix_all_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Исправляет всех участников с нарушениями"""
        await interaction.response.defer(ephemeral=True)
        
        if not self.violations_data:
            await interaction.followup.send("❌ Нет нарушений для исправления!", ephemeral=True)
            return
        
        # Отправляем уведомление о начале процесса
        await interaction.followup.send(
            f"🔄 Начинаю исправление {len(self.violations_data)} участников...",
            ephemeral=True
        )
        
        fixed_count = 0
        failed_count = 0
        
        for violation in self.violations_data:
            member = violation['member']
            new_nick = violation['new_nick']
            
            try:
                await member.edit(nick=new_nick if new_nick else None)
                fixed_count += 1
                
                # Логируем в консоль
                time_str, date_str = get_moscow_time()
                print(f"[{time_str} МСК] ✅ Исправлен ник: {member.name}")
                print(f"   Старый: {member.nick or member.display_name}")
                print(f"   Новый: {new_nick or member.name}")
                
                await asyncio.sleep(0.5)  # Задержка между изменениями
            except discord.Forbidden:
                failed_count += 1
                print(f"[ОШИБКА] Нет прав для изменения ника: {member.name}")
            except Exception as e:
                failed_count += 1
                print(f"[ОШИБКА] Не удалось изменить ник {member.name}: {e}")
        
        # Отправляем итоговый результат
        result_embed = discord.Embed(
            title="✅ Исправление завершено",
            color=0x2ecc71
        )
        result_embed.add_field(name="Успешно исправлено", value=f"**{fixed_count}**", inline=True)
        result_embed.add_field(name="Ошибок", value=f"**{failed_count}**", inline=True)
        
        time_str, date_str = get_moscow_time()
        result_embed.set_footer(text=f"{time_str} МСК | {date_str}")
        
        await interaction.followup.send(embed=result_embed, ephemeral=True)
        
        # Обновляем список нарушений
        self.violations_data = []
        self.page = 0
        self.update_buttons()
        await interaction.message.edit(embed=self.get_embed(), view=self)
    
    @discord.ui.button(label="🔄 Обновить", style=discord.ButtonStyle.primary, custom_id="refresh")
    async def refresh_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Обновляет список нарушений"""
        await interaction.response.defer()
        
        # Повторная проверка всех участников
        guild = interaction.guild
        new_violations = []
        
        for member in guild.members:
            if not member.bot:
                invalid_tags, new_nick = check_tags_validity(member)
                if invalid_tags:
                    new_violations.append({
                        'member': member,
                        'invalid_tags': invalid_tags,
                        'new_nick': new_nick
                    })
        
        self.violations_data = new_violations
        self.page = 0
        self.max_pages = (len(new_violations) - 1) // self.per_page + 1 if new_violations else 1
        self.update_buttons()
        
        await interaction.followup.send("✅ Список обновлён!", ephemeral=True)
        await interaction.message.edit(embed=self.get_embed(), view=self)

async def setup_tags_commands(bot):
    """Настройка команд для работы с тегами"""
    
    @bot.tree.command(name="btags", description="Проверка участников на невалидные теги в никах")
    async def btags_command(interaction: discord.Interaction):
        """
        Команда для проверки тегов (только для кураторов)
        """
        # Проверка роли куратора
        CURATOR_ROLE_ID = 1385729294789120271
        
        if not any(role.id == CURATOR_ROLE_ID for role in interaction.user.roles):
            error_embed = discord.Embed(
                title="❌ Недостаточно прав",
                description="Эта команда доступна только для **кураторов сервера Discord**.",
                color=0xe74c3c
            )
            error_embed.set_footer(text=f"Требуемая роль ID: {CURATOR_ROLE_ID}")
            await interaction.response.send_message(embed=error_embed, ephemeral=True)
            return
        
        # Отправляем начальное сообщение
        await interaction.response.defer()
        
        # Логируем в вебхук
        initiator_info = await format_user_safe(interaction.user, interaction.guild)
        await send_webhook_log(
            f"📋 **Запущена команда /btags**\n"
            f"Инициатор: {initiator_info}\n"
            f"Начинаем проверку всех участников...",
            color=0x3498db
        )
        
        # Проверяем всех участников
        violations_data = []
        
        for member in interaction.guild.members:
            if not member.bot:
                invalid_tags, new_nick = check_tags_validity(member)
                if invalid_tags:
                    violations_data.append({
                        'member': member,
                        'invalid_tags': invalid_tags,
                        'new_nick': new_nick
                    })
        
        # Логируем результат в вебхук
        await send_webhook_log(
            f"✅ **Команда /btags завершена**\n"
            f"Инициатор: {initiator_info}\n"
            f"Найдено нарушений: **{len(violations_data)}**",
            color=0x2ecc71 if len(violations_data) == 0 else 0xe67e22
        )
        
        # Создаём интерактивное меню
        view = TagViolationView(violations_data)
        embed = view.get_embed()
        
        await interaction.followup.send(embed=embed, view=view)

