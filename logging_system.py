import asyncio
import aiohttp
import discord
from config import Config
from utils import get_moscow_time

log_queue = asyncio.Queue(maxsize=1000)

async def send_log(key, content, image=None, thumb=None, footer_id=None, images=None):
    """Добавляет лог в очередь для отправки"""
    if not log_queue.full():
        await log_queue.put({
            "key": key, 
            "content": content, 
            "image": image, 
            "thumb": thumb, 
            "footer_id": footer_id,
            "images": images or []
        })

async def send_webhook_log(content, color=0x2ecc71):
    """
    Отправка логов в вебхук Discord (если настроен)
    """
    if not Config.WEBHOOK_URL:
        return
    
    try:
        async with aiohttp.ClientSession() as session:
            embed = {
                "description": content,
                "color": color,
                "footer": {
                    "text": f"Лог бота • {get_moscow_time()[0]} МСК | {get_moscow_time()[1]}"
                }
            }
            
            payload = {"embeds": [embed]}
            
            await session.post(Config.WEBHOOK_URL, json=payload)
    except:
        pass  # Игнорируем ошибки вебхука

async def log_processor(bot):
    """Обработчик очереди логов"""
    while True:
        try:
            if not log_queue.empty():
                data = await log_queue.get()
                try:
                    channel = bot.get_channel(Config.THREADS.get(data['key']))
                    if channel:
                        embed = discord.Embed(description=data['content'], color=0x2b2d31)
                        if data['image']: 
                            embed.set_image(url=data['image'])
                        if data['thumb']: 
                            embed.set_thumbnail(url=data['thumb'])
                        
                        # Формат футера: время МСК | дата
                        time_str, date_str = get_moscow_time()
                        if data['footer_id']:
                            embed.set_footer(text=f"ID: {data['footer_id']}  •  {time_str} МСК | {date_str}")
                        else:
                            embed.set_footer(text=f"{time_str} МСК | {date_str}")
                        
                        # Отправка основного embed
                        await channel.send(embed=embed)
                        
                        # Отправка картинок отдельными embed'ами
                        if data['images']:
                            for img_url in data['images']:
                                try:
                                    img_embed = discord.Embed(color=0x2b2d31)
                                    img_embed.set_image(url=img_url)
                                    await channel.send(embed=img_embed)
                                    await asyncio.sleep(0.15)
                                except:
                                    pass
                        
                        await asyncio.sleep(0.2)
                except: 
                    pass
                finally: 
                    log_queue.task_done()
            else:
                await asyncio.sleep(0.4)
        except:
            await asyncio.sleep(0.4)

