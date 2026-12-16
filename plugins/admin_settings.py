from pyrogram import Client, filters
from config import OWNER_ID
from settings import settings

owner_only = filters.private & filters.user(OWNER_ID)


def _parse_id(message):
    """ID dari argumen, atau dari pengguna yang dibalas."""
    if message.reply_to_message and message.reply_to_message.from_user:
        return message.reply_to_message.from_user.id
    if len(message.command) == 2 and message.command[1].lstrip("-").isdigit():
        return int(message.command[1])
    return None


@Client.on_message(owner_only & filters.command("settings"))
async def show_settings(client, message):
    """Show full bot configuration and available commands."""

    # Force sub channels info
    fsub_count = len(settings.force_sub)
    if settings.force_sub:
        fsub_list = ", ".join(str(c) for c in settings.force_sub)
        fsub_text = f"{fsub_count}"
    else:
        fsub_list = "None"
        fsub_text = "0"

    # Admins info
    admins_sorted = sorted(settings.admins)
    admins_count = len(admins_sorted)
    admins_list = ", ".join(str(a) for a in admins_sorted)

    text = (
        "⚙️ **Bot Configuration:**\n\n"
        f"👤 Owner: `{OWNER_ID}`\n"
        f"👥 Admins ({admins_count}): {admins_list}\n"
        f"📢 Force Sub Channels ({fsub_text}): {fsub_list}\n"
        f"💾 DB Channel: `{settings.channel_id}`\n\n"
        "**Available Commands:**\n\n"
        "`/addforcesub <id>` — Add a channel to the force sub list\n"
        "`/delforcesub <id>` — Remove a specific channel\n"
        "`/listforcesub` — Show all required channels + invite links\n"
        "`/clearforcesub` — Disable force sub entirely (remove all)\n"
        "`/setforcesub <id>` — Replace all with one channel (legacy)\n"
        "`/setdbchannel <id>` — Change the database channel\n"
        "`/admins` — List all administrators\n"
        "`/addadmin <user_id>` — Add a new administrator\n"
        "`/deladmin <user_id>` — Remove an administrator\n"
        "`/settings` — Show this configuration\n"
    )

    await message.reply(text)


@Client.on_message(owner_only & filters.command("admins"))
async def list_admins(client, message):
    await message.reply("Admin:\n" + "\n".join(f"{a}" for a in sorted(settings.admins)))


@Client.on_message(owner_only & filters.command("addadmin"))
async def add_admin(client, message):
    uid = _parse_id(message)
    if uid is None:
        return await message.reply("Penggunaan: /addadmin <user_id> (atau balas pesan pengguna)")
    settings.add_admin(uid)
    await message.reply(f"Menambahkan admin {uid}")


@Client.on_message(owner_only & filters.command("deladmin"))
async def del_admin(client, message):
    uid = _parse_id(message)
    if uid is None:
        return await message.reply("Penggunaan: /deladmin <user_id> (atau balas pesan pengguna)")
    ok = settings.del_admin(uid)
    await message.reply(f"Menghapus {uid}" if ok else "Bukan admin, atau itu adalah pemilik (tidak dapat dihapus).")


# =====================================================================
# FORCE SUB MANAGEMENT — UNLIMITED CHANNELS
# =====================================================================

@Client.on_message(owner_only & filters.command("addforcesub"))
async def add_forcesub(client, message):
    """Add a channel to the force sub list."""
    if len(message.command) != 2 or not message.command[1].lstrip("-").isdigit():
        return await message.reply(
            "Penggunaan: /addforcesub <channel_id>\n"
            "Contoh: /addforcesub -1001234567890\n\n"
            "Pastikan bot adalah admin di saluran tersebut dengan izin Undang Pengguna Melalui Tautan."
        )
    cid = int(message.command[1])
    if cid in settings.force_sub:
        return await message.reply(f"Saluran {cid} sudah ada dalam daftar wajib masuk.")
    try:
        chat = await client.get_chat(cid)
        link = chat.invite_link or await client.export_chat_invite_link(cid)
    except Exception as e:
        return await message.reply(
            f"Tidak dapat menggunakan saluran itu: {e}\n"
            "Pastikan bot adalah admin di sana dengan izin Undang Pengguna Melalui Tautan."
        )
    # Store invite link on client for start.py to use
    if not hasattr(client, "invitelinks"):
        client.invitelinks = {}
    client.invitelinks[cid] = link
    settings.add_force_sub(cid)
    await message.reply(
        f"✅ Saluran {cid} ditambahkan ke wajib masuk.\n"
        f"Total saluran wajib masuk: {len(settings.force_sub)}"
    )


@Client.on_message(owner_only & filters.command("delforcesub"))
async def del_forcesub(client, message):
    """Remove a channel from the force sub list."""
    if len(message.command) != 2 or not message.command[1].lstrip("-").isdigit():
        return await message.reply(
            "Penggunaan: /delforcesub <channel_id>\n"
            "Contoh: /delforcesub -1001234567890"
        )
    cid = int(message.command[1])
    ok = settings.del_force_sub(cid)
    if ok:
        # Remove invite link from client cache
        if hasattr(client, "invitelinks"):
            client.invitelinks.pop(cid, None)
        await message.reply(
            f"✅ Saluran {cid} dihapus dari wajib masuk.\n"
            f"Total saluran wajib masuk: {len(settings.force_sub)}"
        )
    else:
        await message.reply(f"Saluran {cid} tidak ditemukan dalam daftar wajib masuk.")


@Client.on_message(owner_only & filters.command("listforcesub"))
async def list_forcesub(client, message):
    """List all force sub channels with their invite links."""
    if not settings.force_sub:
        return await message.reply("Belum ada saluran wajib masuk.\nGunakan /addforcesub <channel_id> untuk menambahkan.")

    lines = ["📋 Daftar saluran wajib masuk:\n"]
    for i, cid in enumerate(settings.force_sub, 1):
        link = getattr(client, "invitelinks", {}).get(cid, "(link belum tersedia)")
        lines.append(f"{i}. {cid}\n   Link: {link}")

    lines.append(f"\nTotal: {len(settings.force_sub)} saluran")
    await message.reply("\n".join(lines))


@Client.on_message(owner_only & filters.command("clearforcesub"))
async def clear_forcesub(client, message):
    """Remove ALL force sub channels at once."""
    count = len(settings.force_sub)
    settings.set_force_sub(0)  # Sets to empty list
    client.invitelinks = {}
    await message.reply(
        f"✅ Wajib masuk dinonaktifkan. {count} saluran dihapus.\n"
        "Semua pengguna sekarang bisa langsung menggunakan bot."
    )


@Client.on_message(owner_only & filters.command("setforcesub"))
async def set_forcesub(client, message):
    """Replace ALL force sub channels with a single one (legacy behavior)."""
    if len(message.command) != 2 or not message.command[1].lstrip("-").isdigit():
        return await message.reply(
            "Penggunaan: /setforcesub <channel_id>  (0 = nonaktifkan)\n\n"
            "⚠️ Ini akan MENGGANTI semua saluran wajib masuk yang ada.\n"
            "Gunakan /addforcesub dan /delforcesub untuk mengelola individual."
        )
    cid = int(message.command[1])
    if cid == 0:
        settings.set_force_sub(0)
        client.invitelinks = {}
        return await message.reply("Wajib masuk dinonaktifkan (semua saluran dihapus).")
    try:
        chat = await client.get_chat(cid)
        link = chat.invite_link or await client.export_chat_invite_link(cid)
    except Exception as e:
        return await message.reply(
            f"Tidak dapat menggunakan saluran itu: {e}\n"
            "Pastikan bot adalah admin di sana dengan izin Undang Pengguna Melalui Tautan."
        )
    client.invitelinks = {cid: link}
    settings.set_force_sub(cid)
    await message.reply(
        f"Wajib masuk diatur ke {cid}.\n"
        f"⚠️ Semua saluran sebelumnya telah diganti.\n"
        f"Total saluran wajib masuk: {len(settings.force_sub)}"
    )


@Client.on_message(owner_only & filters.command("setdbchannel"))
async def set_dbchannel(client, message):
    if len(message.command) != 2 or not message.command[1].lstrip("-").isdigit():
        return await message.reply("Penggunaan: /setdbchannel <channel_id>")
    cid = int(message.command[1])
    try:
        chat = await client.get_chat(cid)
        test = await client.send_message(chat.id, "Pesan Uji Coba")
        await test.delete()
    except Exception as e:
        return await message.reply(f"Bot tidak dapat mengirim pesan di saluran itu: {e}")
    client.db_channel = chat
    settings.set_channel(cid)
    await message.reply(
        f"Saluran DB diatur ke {cid}.\n\n"
        "⚠️ Tautan yang dibuat sebelum perubahan ini akan berhenti berfungsi."
    )
