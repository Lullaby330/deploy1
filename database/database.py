from config import DB_URI, DB_NAME


def is_postgres() -> bool:
    return DB_URI.startswith("postgres://") or DB_URI.startswith("postgresql://")


if is_postgres():
    # Use SQLAlchemy for PostgreSQL
    from database.sql import (
        present_user,
        add_user,
        full_userbase,
        del_user,
        get_setting,
        set_setting,
    )
else:
    # Use pymongo for MongoDB
    import pymongo
    client = pymongo.MongoClient(DB_URI)
    database = client[DB_NAME]
    user_data = database['users']
    settings_col = database['settings']

    async def present_user(user_id: int):
        found = user_data.find_one({'_id': user_id})
        return found is not None

    async def add_user(user_id: int):
        user_data.insert_one({'_id': user_id})

    async def full_userbase():
        user_docs = user_data.find()
        return [doc['_id'] for doc in user_docs]

    async def del_user(user_id: int):
        user_data.delete_one({'_id': user_id})

    def get_setting(key: str):
        doc = settings_col.find_one({"_id": "main"}) or {}
        return doc.get(key)

    def set_setting(**kwargs):
        settings_col.update_one({"_id": "main"}, {"$set": kwargs}, upsert=True)
