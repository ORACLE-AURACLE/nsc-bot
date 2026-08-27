import os
import asyncio

from dotenv import load_dotenv
from telegram import Bot


load_dotenv()


async def main():

    token = os.getenv("BOT_TOKEN")

    bot = Bot(token)

    me = await bot.get_me()

    print("BOT CONNECTED!")
    print("Name:", me.first_name)
    print("Username:", me.username)

    webhook = await bot.get_webhook_info()

    print("\nWEBHOOK INFORMATION:")
    print("URL:", webhook.url)
    print("Pending updates:", webhook.pending_update_count)


asyncio.run(main())