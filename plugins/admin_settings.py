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
    """Show bot configuration (simplified)."""

    fsub_count = len(settings.force_sub)
    fsub_text = ", ".join(str(c) for c in settings.force_sub) if settings.force_sub else "None"
    admins_sorted = sorted(settings.admins)

    text = (
        f"👤 Owner: {OWNER_ID}\n"
        f"👥 Admins ({len(admins_sorted)}): {', '.join(str(a) for a in admins_sorted)}\n"
        f"📢 Force Sub ({fsub_count}): {fsub_text}\n"
        f"💾 DB Channel: {settings.channel_id}\n\n"
        "**Commands:**\n"
        "/addforcesub <id> [id2] ... — Add channel(s)\n"
        "/delforcesub <id> [id2] ... — Remove channel(s)\n"
        "/listforcesub — List all channels\n"
        "/clearforcesub — Disable force sub\n"
        "/setforcesub <id1> <id2> ... — Replace all with given IDs\n"
        "/setdbchannel <id> — Change DB channel\n"
        "/admins — List admins\n"
        "/addadmin <user_id> — Add admin\n"
        "/deladmin <user_id> — Remove admin\n\n"
        "**Contoh setforcesub multiple:**\n"
        "`/setforcesub -1001111111 -1002222222 -1003333333`\n"
        "Atau `/setforcesub 0` untuk nonaktifkan semua."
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
    """Add one or more channels to the force sub list."""
    args = message.command[1:]
    if not args:
        return await message.reply(
            "Penggunaan: /addforcesub <channel_id> [channel_id2] ...\n"
            "Contoh: /addforcesub -1001234567890 -1009876543210\n\n"
            "Pastikan bot adalah admin di saluran tersebut."
        )

    added = []
    errors = []
    for arg in args:
        if not arg.lstrip("-").isdigit():
            errors.append(arg)
            continue
        cid = int(arg)
        if cid in settings.force_sub:
            errors.append(f"{cid} (sudah ada)")
            continue
        try:
            chat = await client.get_chat(cid)
            link = chat.invite_link or await client.export_chat_invite_link(cid)
            client.invitelinks[cid] = link
            settings.add_force_sub(cid)
            added.append(cid)
        except Exception as e:
            errors.append(f"{cid}: {e}")

    reply_parts = []
    if added:
        reply_parts.append(f"✅ Ditambahkan: {', '.join(str(c) for c in added)}")
    if errors:
        reply_parts.append(f"⚠️ Gagal: {', '.join(errors)}")
    reply_parts.append(f"Total force sub: {len(settings.force_sub)}")
    await message.reply("\n".join(reply_parts))


@Client.on_message(owner_only & filters.command("delforcesub"))
async def del_forcesub(client, message):
    """Remove one or more channels from the force sub list."""
    args = message.command[1:]
    if not args:
        return await message.reply("Penggunaan: /delforcesub <channel_id>")

    removed = []
    not_found = []
    for arg in args:
        if not arg.lstrip("-").isdigit():
            not_found.append(arg)
            continue
        cid = int(arg)
        if settings.del_force_sub(cid):
            client.invitelinks.pop(cid, None)
            removed.append(cid)
        else:
            not_found.append(str(cid))

    reply_parts = []
    if removed:
        reply_parts.append(f"✅ Dihapus: {', '.join(str(c) for c in removed)}")
    if not_found:
        reply_parts.append(f"⚠️ Tidak ditemukan: {', '.join(not_found)}")
    reply_parts.append(f"Total force sub: {len(settings.force_sub)}")
    await message.reply("\n".join(reply_parts))


@Client.on_message(owner_only & filters.command("listforcesub"))
async def list_forcesub(client, message):
    """List all force sub channels with their invite links."""
    if not settings.force_sub:
        return await message.reply("Belum ada saluran wajib masuk.\nGunakan /addforcesub untuk menambahkan.")

    lines = ["📋 Force Sub Channels:\n"]
    for i, cid in enumerate(settings.force_sub, 1):
        link = getattr(client, "invitelinks", {}).get(cid, "(no link)")
        lines.append(f"{i}. {cid}")
        lines.append(f"   {link}")

    lines.append(f"\nTotal: {len(settings.force_sub)}")
    await message.reply("\n".join(lines))


@Client.on_message(owner_only & filters.command("clearforcesub"))
async def clear_forcesub(client, message):
    """Remove ALL force sub channels at once."""
    count = len(settings.force_sub)
    settings.set_force_sub(0)
    client.invitelinks = {}
    await message.reply(f"✅ Force sub dinonaktifkan. {count} saluran dihapus.")


@Client.on_message(owner_only & filters.command("setforcesub"))
async def set_forcesub(client, message):
    """Replace ALL force sub channels with the given list of IDs."""
    args = message.command[1:]
    if not args:
        return await message.reply(
            "Penggunaan: /setforcesub <id1> <id2> <id3> ...\n"
            "Contoh: /setforcesub -1001111111 -1002222222 -1003333333\n"
            "Atau: /setforcesub 0 (untuk nonaktifkan semua)\n\n"
            "⚠️ Ini akan MENGGANTI semua force sub yang ada."
        )

    # If single "0", disable force sub
    if len(args) == 1 and args[0] == "0":
        settings.set_force_sub(0)
        client.invitelinks = {}
        return await message.reply("✅ Force sub dinonaktifkan.")

    # Parse all IDs
    new_ids = []
    errors = []
    for arg in args:
        if not arg.lstrip("-").isdigit():
            errors.append(arg)
            continue
        new_ids.append(int(arg))

    if not new_ids:
        return await message.reply(f"⚠️ Tidak ada ID valid. Gagal: {', '.join(errors)}")

    # Validate each channel and get invite links
    new_links = {}
    failed = []
    for cid in new_ids:
        try:
            chat = await client.get_chat(cid)
            link = chat.invite_link or await client.export_chat_invite_link(cid)
            new_links[cid] = link
        except Exception as e:
            failed.append(f"{cid}: {e}")

    if not new_links:
        return await message.reply(f"❌ Semua saluran gagal:\n{chr(10).join(failed)}")

    # Set the new force sub list
    settings.set_force_sub(new_links.keys().__class__ and list(new_links.keys()))
    # Actually let me just set it directly
    settings.force_sub = list(new_links.keys())
    settings._save(force_sub=settings.force_sub)
    client.invitelinks = new_links

    reply = f"✅ Force sub diatur ke {len(new_links)} saluran:\n"
    reply += ", ".join(str(c) for c in new_links.keys())
    if failed:
        reply += f"\n⚠️ Gagal: {', '.join(failed)}"
    await message.reply(reply)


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
    await message.reply(f"Saluran DB diatur ke {cid}.\n⚠️ Tautan lama akan berhenti berfungsi.")
