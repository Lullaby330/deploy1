# Modified Telegram File Sharing Bot - PostgreSQL & MongoDB Support

This is a modified version of the Lullaby330/model repository, adding PostgreSQL support while maintaining MongoDB compatibility. The bot can now work with both database types using the same codebase.

## New Features

### 1. Dual Database Support
- **PostgreSQL**: Full support with SSL mode handling (works with Aiven, Supabase, etc.)
- **MongoDB**: Original MongoDB support maintained
- Automatic detection based on DATABASE_URL format

### 2. Dynamic Configuration via Database
Administrators (specifically the owner) can change critical bot settings directly through Telegram commands, with changes saved to your database (PostgreSQL or MongoDB).

The following settings can be changed dynamically:
- **Database Channel ID** (`CHANNEL_ID`): The channel where the bot stores files.
- **Force Subscribe Channels** (`FORCE_SUB_CHANNEL`): Channels/groups users must join to use the bot. **Now supports UNLIMITED channels!**
- **Admin List** (`ADMINS`): Users who can manage the bot (generate links, broadcast, etc.).

### 3. Unlimited Force Subscribe 🆕
You can now require users to join **multiple/unlimited** channels before they can use the bot. Each channel gets its own join button.

### 4. Admin Management Commands
Commands available for the bot owner to manage admins and core settings:

| Command | Description |
|---------|-------------|
| `/settings` | View current bot configuration + command list |
| `/admins` | List all current bot administrators |
| `/addadmin <user_id>` | Add a new administrator |
| `/deladmin <user_id>` | Remove an administrator |
| `/setdbchannel <channel_id>` | Change the database channel |
| `/addforcesub <channel_id>` | Add a channel to force sub list |
| `/delforcesub <channel_id>` | Remove a channel from force sub list |
| `/listforcesub` | Show all required channels + invite links |
| `/clearforcesub` | Disable force sub entirely (remove all) |
| `/setforcesub <channel_id\|0>` | Replace all force sub with single channel (legacy) |

## Setup

### For PostgreSQL (Aiven/Supabase/etc.)
Set your environment variable:
```
DATABASE_URL=postgres://avnadmin:AVNS_ISASKsPTuH5Qas6wj66@pg-3e2fe3d7-lullaby-ea3b.j.aivencloud.com:17332/defaultdb?sslmode=require
```
The bot will automatically detect PostgreSQL from the connection string and handle SSL properly.

### For MongoDB
Set your environment variable:
```
DATABASE_URL=mongodb+srv://username:password@cluster.mongodb.net/?retryWrites=true&w=majority
DATABASE_NAME=your_database_name
```

### Required Environment Variables
- `TG_BOT_TOKEN`: Your Telegram bot token from @BotFather
- `APP_ID`: Your API ID from my.telegram.org
- `API_HASH`: Your API Hash from my.telegram.org
- `OWNER_ID`: Your Telegram user ID
- `DATABASE_URL`: Database connection string (PostgreSQL or MongoDB)
- `DATABASE_NAME`: Database name (required for MongoDB only)
- `CHANNEL_ID`: Initial DB channel ID (will be stored in DB after first run)
- `FORCE_SUB_CHANNEL`: Initial force sub channel ID (0 to disable initially)
- `ADMINS`: Space-separated list of admin IDs

### Installation
1. **Clone/Fork the Repository**: Get this modified code.
2. **Install Dependencies**:
   ```
   pip install -r requirements.txt
   ```
3. **Set Environment Variables**: Set all required variables as described above.
4. **Run the Bot**:
   ```
   python3 main.py
   ```
   Or deploy using Docker/Heroku/Railway/Koyeb as per the original instructions.

## Important Notes

### PostgreSQL SSL Mode
The bot automatically handles `sslmode=require` in your connection string. No additional configuration needed!

### Database Migration
If switching between databases:
- Changing the `CHANNEL_ID` (database channel) will invalidate existing links generated from the old channel.
- Users will need new links to access files.
- User data will start fresh in the new database.

### Table Structure (PostgreSQL)
The bot automatically creates the following tables:
- `users`: Stores user IDs
- `settings`: Stores dynamic bot configuration (force_sub stored as TEXT comma-separated)

## Credits
Based on the original work by CodeXBotz and modified by Lullaby330.
PostgreSQL support added to allow dual database compatibility.
Unlimited force subscribe feature added.

## License
Original license applies. See LICENSE file.
