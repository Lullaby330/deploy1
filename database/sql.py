import threading

from sqlalchemy import TEXT, Column, BigInteger, String, create_engine, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import scoped_session, sessionmaker

from config import DB_URI


def start() -> scoped_session:
    engine = create_engine(DB_URI, client_encoding="utf8")
    BASE.metadata.bind = engine
    BASE.metadata.create_all(engine)
    return scoped_session(sessionmaker(bind=engine, autoflush=False))


BASE = declarative_base()
SESSION = start()

INSERTION_LOCK = threading.RLock()


class Users(BASE):
    __tablename__ = "users"
    user_id = Column(BigInteger, primary_key=True)

    def __init__(self, user_id):
        self.user_id = user_id


Users.__table__.create(checkfirst=True)


class Settings(BASE):
    __tablename__ = "settings"
    id = Column(String(50), primary_key=True)
    force_sub = Column(TEXT, default="0")  # Changed from BigInteger to TEXT
    channel_id = Column(BigInteger, default=0)
    admins = Column(TEXT)  # Store as comma-separated string

    def __init__(self, id):
        self.id = id


Settings.__table__.create(checkfirst=True)

# Migration: ensure force_sub column is TEXT type (for upgrades from old BIGINT schema)
try:
    _conn = SESSION.connection if hasattr(SESSION, 'connection') else SESSION.get_bind().connect()
    _result = _conn.execute(text("SELECT data_type FROM information_schema.columns WHERE table_name = 'settings' AND column_name = 'force_sub'"))
    _row = _result.fetchone()
    if _row and _row[0] != "text":
        _conn.execute(text("ALTER TABLE settings ALTER COLUMN force_sub TYPE TEXT USING force_sub::TEXT"))
        _conn.commit()
except Exception:
    try:
        SESSION.rollback()
    except Exception:
        pass


async def present_user(user_id: int):
    try:
        user = SESSION.query(Users).get(user_id)
        return user is not None
    finally:
        SESSION.close()


async def add_user(user_id: int):
    with INSERTION_LOCK:
        user = SESSION.query(Users).get(user_id)
        if not user:
            usr = Users(user_id)
            SESSION.add(usr)
            SESSION.commit()


async def full_userbase():
    users = SESSION.query(Users.user_id).all()
    SESSION.close()
    return [user[0] for user in users]


async def del_user(user_id: int):
    with INSERTION_LOCK:
        SESSION.query(Users).filter(Users.user_id == user_id).delete()
        SESSION.commit()


# Settings functions
def get_setting(key: str):
    try:
        setting = SESSION.query(Settings).get("main")
        if setting:
            return getattr(setting, key, None)
        return None
    finally:
        SESSION.close()


def set_setting(**kwargs):
    with INSERTION_LOCK:
        setting = SESSION.query(Settings).get("main")
        if not setting:
            setting = Settings("main")
            SESSION.add(setting)

        for key, value in kwargs.items():
            setattr(setting, key, value)

        SESSION.commit()
