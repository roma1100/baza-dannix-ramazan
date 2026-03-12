from pymongo import MongoClient
from django.conf import settings

_client: MongoClient | None = None


def get_mongo_client() -> MongoClient:
    global _client
    if _client is None:
        cfg = settings.MONGODB_SETTINGS
        _client = MongoClient(cfg["HOST"], cfg["PORT"])
    return _client


def get_db():
    return get_mongo_client()[settings.MONGODB_SETTINGS["DB"]]


def get_games_collection():
    return get_db()["games"]


def get_reviews_collection():
    return get_db()["reviews"]


def get_stats_collection():
    return get_db()["game_stats"]
