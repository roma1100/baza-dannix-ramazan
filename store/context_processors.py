"""
Контекстные процессоры для шаблонов магазина.
"""


def cart_count(request) -> dict:
    """Добавляет количество товаров в корзине в контекст всех шаблонов."""
    count = 0
    if request.user.is_authenticated:
        try:
            count = request.user.cart.get_items_count()
        except Exception:
            count = 0
    return {"cart_count": count}
