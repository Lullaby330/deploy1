from pyrogram import filters
from config import DB_URI, OWNER_ID
from config import ADMINS as ENV_ADMINS
from config import FORCE_SUB_CHANNEL as ENV_FSUB
from config import CHANNEL_ID as ENV_CHANNEL
from database.database import get_setting, set_setting


class _Settings:
    def __init__(self):
        # Handle force_sub as a LIST of channel IDs (was single value before)
        raw_fsub = get_setting("force_sub") or ENV_FSUB
        if isinstance(raw_fsub, str):
            self.force_sub = [int(x.strip()) for x in raw_fsub.split(",") if x.strip() and int(x.strip()) != 0]
        elif isinstance(raw_fsub, (list, tuple)):
            self.force_sub = [int(x) for x in raw_fsub if int(x) != 0]
        else:
            self.force_sub = []

        self.channel_id = get_setting("channel_id") or ENV_CHANNEL

        admins_str = get_setting("admins")
        if admins_str:
            # Parse comma-separated string for PostgreSQL or list for MongoDB
            if isinstance(admins_str, str):
                admins_list = [int(x) for x in admins_str.split(",") if x.strip()]
            else:
                admins_list = admins_str
            self.admins = set(admins_list) | set(ENV_ADMINS) | {OWNER_ID}
        else:
            self.admins = set(ENV_ADMINS) | {OWNER_ID}

    def _save(self, **fields):
        # Convert list to comma-separated string for PostgreSQL compatibility
        if "admins" in fields and isinstance(fields["admins"], list):
            fields["admins"] = ",".join(str(x) for x in fields["admins"])
        if "force_sub" in fields and isinstance(fields["force_sub"], list):
            fields["force_sub"] = ",".join(str(x) for x in fields["force_sub"])
        set_setting(**fields)

    def set_force_sub(self, cid: int):
        """Legacy method - sets a single force sub channel (replaces all)."""
        self.force_sub = [cid] if cid != 0 else []
        self._save(force_sub=self.force_sub)

    def add_force_sub(self, cid: int):
        """Add a channel to the force sub list."""
        if cid not in self.force_sub:
            self.force_sub.append(cid)
            self._save(force_sub=self.force_sub)

    def del_force_sub(self, cid: int) -> bool:
        """Remove a channel from the force sub list."""
        if cid in self.force_sub:
            self.force_sub.remove(cid)
            self._save(force_sub=self.force_sub)
            return True
        return False

    def set_channel(self, cid: int):
        self.channel_id = cid
        self._save(channel_id=cid)

    def add_admin(self, uid: int):
        self.admins.add(uid)
        self._save(admins=list(self.admins))

    def del_admin(self, uid: int) -> bool:
        if uid == OWNER_ID or uid not in self.admins:
            return False
        self.admins.discard(uid)
        self._save(admins=list(self.admins))
        return True


settings = _Settings()


async def _is_admin(_, __, m):
    return bool(m.from_user) and m.from_user.id in settings.admins


async def _is_db_channel(_, __, m):
    return bool(m.chat) and m.chat.id == settings.channel_id


admin_filter = filters.create(_is_admin)             # replaces filters.user(ADMINS)
db_channel_filter = filters.create(_is_db_channel)   # replaces filters.chat(CHANNEL_ID)
