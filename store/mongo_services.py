
from __future__ import annotations

from datetime import datetime

from bson import ObjectId
from bson.errors import InvalidId

from gameshop.mongo import (
    get_games_collection,
    get_reviews_collection,
    get_stats_collection,
)


_VIEW_HISTORY_LIMIT = 100


def _serialize(doc: dict) -> dict:
    doc["_id"] = str(doc["_id"])
    doc["id"]  = doc["_id"]
    return doc




_SORT_MAP: dict[str, list] = {
    "title":      [("title", 1)],
    "price_asc":  [("price", 1)],
    "price_desc": [("price", -1)],
    "rating":     [("rating", -1)],
    "new":        [("created_at", -1)],
}


def get_all_games(
    genre: str = "",
    search: str = "",
    sort_by: str = "title",
    limit: int | None = None,
) -> list[dict]:

    col = get_games_collection()

    query: dict = {}
    if genre:
        query["genre"] = genre
    if search:
        query["$or"] = [
            {"title":       {"$regex": search, "$options": "i"}},
            {"description": {"$regex": search, "$options": "i"}},
            {"genre":       {"$regex": search, "$options": "i"}},
        ]

    sort = _SORT_MAP.get(sort_by, _SORT_MAP["title"])
    cursor = col.find(query).sort(sort)
    if limit:
        cursor = cursor.limit(limit)

    return [_serialize(doc) for doc in cursor]


def get_game_by_id(game_id: str) -> dict | None:
    """Вернуть одну игру по ObjectId или None, если не найдена / id невалиден."""
    try:
        col = get_games_collection()
        doc = col.find_one({"_id": ObjectId(game_id)})
        return _serialize(doc) if doc else None
    except (InvalidId, Exception):
        return None


def get_genres() -> list[str]:
    """Вернуть все уникальные жанры из коллекции игр."""
    return get_games_collection().distinct("genre")


def search_games(query: str) -> list[dict]:
    """Полнотекстовый поиск по играм (обёртка над get_all_games)."""
    return get_all_games(search=query)


def create_game(data: dict) -> str:
    """Создать новую игру и вернуть её строковый id."""
    col = get_games_collection()
    now = datetime.now()
    data.update({"created_at": now, "updated_at": now})
    result = col.insert_one(data)
    return str(result.inserted_id)



def get_reviews_for_game(game_id: str) -> list[dict]:
    """Вернуть все отзывы для игры, отсортированные по дате (новые первые)."""
    col = get_reviews_collection()
    docs = col.find({"game_id": game_id}).sort("created_at", -1)
    return [_serialize(doc) for doc in docs]


def user_has_reviewed(game_id: str, user_id: int) -> bool:
    """Проверить, оставлял ли пользователь отзыв на игру."""
    col = get_reviews_collection()
    return col.find_one({"game_id": game_id, "user_id": user_id}) is not None


def add_review(
    game_id: str,
    user_id: int,
    username: str,
    rating: int | str,
    text: str,
) -> str:
    """Добавить отзыв и пересчитать средний рейтинг игры."""
    col = get_reviews_collection()
    review = {
        "game_id":    game_id,
        "user_id":    user_id,
        "username":   username,
        "rating":     int(rating),
        "text":       text,
        "created_at": datetime.now(),
    }
    result = col.insert_one(review)
    _recalculate_game_rating(game_id)
    return str(result.inserted_id)


def _recalculate_game_rating(game_id: str) -> None:
    """Пересчитать средний рейтинг игры по всем отзывам."""
    pipeline = [
        {"$match": {"game_id": game_id}},
        {"$group": {"_id": None, "avg": {"$avg": "$rating"}, "count": {"$sum": 1}}},
    ]
    rows = list(get_reviews_collection().aggregate(pipeline))
    if not rows:
        return

    avg_rating = round(rows[0]["avg"], 1)
    review_count = rows[0]["count"]

    try:
        get_games_collection().update_one(
            {"_id": ObjectId(game_id)},
            {"$set": {"rating": avg_rating, "reviews_count": review_count}},
        )
    except (InvalidId, Exception):
        pass


# ────────────────────────────────────────────────────────────
# СТАТИСТИКА ПРОСМОТРОВ
# ────────────────────────────────────────────────────────────

def increment_view(game_id: str, user_id: int | None = None) -> None:
    """Увеличить счётчик просмотров и добавить запись в историю."""
    col = get_stats_collection()
    now = datetime.now()
    col.update_one(
        {"game_id": game_id},
        {
            "$inc": {"views": 1},
            "$set": {"last_viewed": now},
            "$push": {
                "view_history": {
                    "$each":  [{"user_id": user_id, "timestamp": now}],
                    "$slice": -_VIEW_HISTORY_LIMIT,
                }
            },
        },
        upsert=True,
    )


def get_game_stats(game_id: str) -> dict:
    """Вернуть статистику просмотров игры (или пустую заглушку)."""
    col = get_stats_collection()
    stats = col.find_one({"game_id": game_id})
    if stats:
        stats["_id"] = str(stats["_id"])
        return stats
    return {"game_id": game_id, "views": 0}


def get_popular_games(limit: int = 6) -> list[dict]:
    """Вернуть самые просматриваемые игры."""
    col_stats = get_stats_collection()
    col_games = get_games_collection()

    top_stats = col_stats.find().sort("views", -1).limit(limit)
    games = []
    for stat in top_stats:
        try:
            doc = col_games.find_one({"_id": ObjectId(stat["game_id"])})
            if doc:
                doc = _serialize(doc)
                doc["views"] = stat.get("views", 0)
                games.append(doc)
        except (InvalidId, Exception):
            continue
    return games



def seed_games() -> None:
    """Заполнить MongoDB тестовыми играми (вызывать только один раз)."""
    col = get_games_collection()
    if col.count_documents({}) > 0:
        return

    now = datetime.now()
    games = [
        {
            "title": "Cyberpunk 2077",
            "description": "Открытый мир в антиутопическом мегаполисе будущего. Станьте наёмником V и создайте собственную легенду.",
            "genre": "RPG",
            "price": 1999.00,
            "rating": 4.2,
            "reviews_count": 0,
            "developer": "CD Projekt Red",
            "year": 2020,
            "image": "cyberpunk.jpg",
            "platforms": ["PC", "PS5", "Xbox Series X"],
            "created_at": now,
            "updated_at": now,
        },
        {
            "title": "The Witcher 3: Wild Hunt",
            "description": "Легендарная RPG с открытым миром. Играйте за Геральта из Ривии в поисках приёмной дочери.",
            "genre": "RPG",
            "price": 999.00,
            "rating": 4.9,
            "reviews_count": 0,
            "developer": "CD Projekt Red",
            "year": 2015,
            "image": "witcher3.jpg",
            "platforms": ["PC", "PS4", "Xbox One", "Switch"],
            "created_at": now,
            "updated_at": now,
        },
        {
            "title": "Red Dead Redemption 2",
            "description": "Эпическое приключение на Диком Западе. История Артура Моргана и банды Ван дер Линде.",
            "genre": "Action-Adventure",
            "price": 2499.00,
            "rating": 4.8,
            "reviews_count": 0,
            "developer": "Rockstar Games",
            "year": 2018,
            "image": "rdr2.jpg",
            "platforms": ["PC", "PS4", "Xbox One"],
            "created_at": now,
            "updated_at": now,
        },
        {
            "title": "Elden Ring",
            "description": "Souls-like RPG от FromSoftware и Джорджа Мартина. Бросьте вызов Межземелью.",
            "genre": "Action RPG",
            "price": 3499.00,
            "rating": 4.7,
            "reviews_count": 0,
            "developer": "FromSoftware",
            "year": 2022,
            "image": "eldenring.jpg",
            "platforms": ["PC", "PS5", "Xbox Series X"],
            "created_at": now,
            "updated_at": now,
        },
        {
            "title": "GTA V",
            "description": "Криминальная сага о трёх преступниках в огромном открытом мире Лос-Сантоса.",
            "genre": "Action-Adventure",
            "price": 1499.00,
            "rating": 4.5,
            "reviews_count": 0,
            "developer": "Rockstar Games",
            "year": 2013,
            "image": "gtav.jpg",
            "platforms": ["PC", "PS4", "PS5", "Xbox One"],
            "created_at": now,
            "updated_at": now,
        },
        {
            "title": "Counter-Strike 2",
            "description": "Культовый командный шутер. Обновлённая версия легендарного CS:GO с новым движком.",
            "genre": "Шутер",
            "price": 0.00,
            "rating": 4.1,
            "reviews_count": 0,
            "developer": "Valve",
            "year": 2023,
            "image": "cs2.jpg",
            "platforms": ["PC"],
            "created_at": now,
            "updated_at": now,
        },
        {
            "title": "Minecraft",
            "description": "Бесконечный мир для строительства и выживания. Создавайте что угодно из блоков.",
            "genre": "Выживание",
            "price": 1299.00,
            "rating": 4.6,
            "reviews_count": 0,
            "developer": "Mojang",
            "year": 2011,
            "image": "minecraft.jpg",
            "platforms": ["PC", "PS4", "Xbox One", "Switch", "Mobile"],
            "created_at": now,
            "updated_at": now,
        },
        {
            "title": "God of War: Ragnarök",
            "description": "Кратос и Атрей путешествуют по девяти мирам навстречу нордическому апокалипсису.",
            "genre": "Action-Adventure",
            "price": 3999.00,
            "rating": 4.9,
            "reviews_count": 0,
            "developer": "Santa Monica Studio",
            "year": 2022,
            "image": "gowr.jpg",
            "platforms": ["PS4", "PS5"],
            "created_at": now,
            "updated_at": now,
        },
    ]

    col.insert_many(games)
    print(f"Добавлено {len(games)} игр в MongoDB.")
