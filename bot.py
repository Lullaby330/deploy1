from aiohttp import web
from plugins import web_server

import pyrogram.utils

pyrogram.utils.MIN_CHANNEL_ID = -1002471464383 #add your channel I'd here start with -100
import pyromod.listen
from pyrogram import Client
from pyrogram.enums import ParseMode
import sys
from datetime import datetime

from config import API_HASH, APP_ID, LOGGER, TG_BOT_TOKEN, TG_BOT_WORKERS, PORT
from settings import settings # Import dynamic settings


name ="""
███████╗██╗░░░██╗██████╗░
██╔════╝╚██╗░██╔╝██╔══██╗
█████╗░░░╚████╔╝░██████╦╝
██╔══╝░░░░╚██╔╝░░██╔══██╗
██║░░░░░░░░██║░░░██████╦╝
╚═╝░░░░░░░░╚═╝░░░╚═════╝░
"""


class Bot(Client):
    def __init__(self):
        super().__init__(
            name="Bot",
            api_hash=API_HASH,
            api_id=APP_ID,
            plugins={
                "root": "plugins"
            },
            workers=TG_BOT_WORKERS,
            bot_token=TG_BOT_TOKEN
        )
        self.LOGGER = LOGGER

    async def start(self):
        await super().start()
        usr_bot_me = await self.get_me()
        self.uptime = datetime.now()

        # Initialize invitelinks dict ALWAYS (even if force_sub is empty)
        self.invitelinks = {}  # Dict: chat_id -> invite_link

        # Validate ALL force sub channels and generate invite links
        if settings.force_sub:  # Non-empty list
            for cid in settings.force_sub:
                try:
                    chat = await self.get_chat(cid)
                    link = chat.invite_link
                    if not link:
                        await self.export_chat_invite_link(cid)
                        link = (await self.get_chat(cid)).invite_link
                    self.invitelinks[cid] = link
                except Exception as a:
                    self.LOGGER(__name__).warning(a)
                    self.LOGGER(__name__).warning(f"Bot can't Export Invite link from Force Sub Channel {cid}!")
                    self.LOGGER(__name__).warning(
                        f"Please Double check the channel ID and Make sure Bot is Admin "
                        f"in channel with Invite Users via Link Permission. "
                        f"Current Force Sub Channels: {settings.force_sub}"
                    )
                    self.LOGGER(__name__).info("\nBot Stopped. Join https://t.me/CodeXBotzSupport for support")
                    sys.exit()

        try:
            db_channel = await self.get_chat(settings.channel_id) # Use dynamic db channel
            self.db_channel = db_channel
            test = await self.send_message(chat_id = db_channel.id, text = "Test Message")
            await test.delete()
        except Exception as e:
            self.LOGGER(__name__).warning(e)
            self.LOGGER(__name__).warning(f"Make Sure bot is Admin in DB Channel, and Double check the CHANNEL_ID Value, Current Value {settings.channel_id}")
            self.LOGGER(__name__).info("\nBot Stopped. Join https://t.me/CodeXBotzSupport for support")
            sys.exit()

        self.set_parse_mode(ParseMode.HTML)
        self.LOGGER(__name__).info(f"Bot Running..!\n\nCreated by \nhttps://t.me/Foryoubabes1")
        self.LOGGER(__name__).info(f""" \n\n       
███████╗██╗░░░██╗██████╗░
██╔════╝╚██╗░██╔╝██╔══██╗
█████╗░░░╚████╔╝░██████╦╝
██╔══╝░░░░╚██╔╝░░██╔══██╗
██║░░░░░░░░██║░░░██████╦╝
╚═╝░░░░░░░░╚═╝░░░╚═════╝░
                                          """)
        self.username = usr_bot_me.username
        #web-response
        app = web.AppRunner(await web_server())
        await app.setup()
        bind_address = "0.0.0.0"
        await web.TCPSite(app, bind_address, PORT).start()

    async def stop(self, *args):
        await super().stop()
        self.LOGGER(__name__).info("Bot stopped.")
