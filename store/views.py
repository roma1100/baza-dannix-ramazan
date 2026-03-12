
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from .models import Cart, CartItem, Order, OrderItem
from .mongo_services import (
    add_review,
    get_all_games,
    get_game_by_id,
    get_game_stats,
    get_genres,
    get_popular_games,
    get_reviews_for_game,
    increment_view,
    search_games,
    user_has_reviewed,
)



def _get_or_create_cart(user) -> Cart:
    cart, _ = Cart.objects.get_or_create(user=user)
    return cart



def index(request):
    """Главная страница — популярные и новые игры."""
    context = {
        "popular_games": get_popular_games(limit=4),
        "new_games":     get_all_games(sort_by="new", limit=8),
    }
    return render(request, "store/index.html", context)


def catalog(request):
    """Каталог игр с фильтрацией по жанру, поиском и сортировкой."""
    genre   = request.GET.get("genre", "")
    search  = request.GET.get("q", "")
    sort_by = request.GET.get("sort", "title")

    context = {
        "games":          get_all_games(genre=genre, search=search, sort_by=sort_by),
        "genres":         get_genres(),
        "selected_genre": genre,
        "search_query":   search,
        "sort_by":        sort_by,
    }
    return render(request, "store/catalog.html", context)


def game_detail(request, game_id: str):
    """Страница отдельной игры с отзывами и статистикой просмотров."""
    game = get_game_by_id(game_id)
    if not game:
        messages.error(request, "Игра не найдена.")
        return redirect("catalog")

    user_id = request.user.id if request.user.is_authenticated else None
    increment_view(game_id, user_id)

    can_review = request.user.is_authenticated and not user_has_reviewed(
        game_id, request.user.id
    )

    context = {
        "game":       game,
        "reviews":    get_reviews_for_game(game_id),
        "stats":      get_game_stats(game_id),
        "can_review": can_review,
    }
    return render(request, "store/game_detail.html", context)


def search(request):
    """Поиск игр по названию, описанию и жанру."""
    query = request.GET.get("q", "")
    context = {
        "games": search_games(query) if query else [],
        "query": query,
    }
    return render(request, "store/search.html", context)



@login_required
def add_review_view(request, game_id: str):
    """Добавить отзыв к игре (только POST)."""
    if request.method == "POST":
        text   = request.POST.get("text", "").strip()
        rating = request.POST.get("rating", 5)

        if not text:
            messages.error(request, "Текст отзыва не может быть пустым.")
        elif user_has_reviewed(game_id, request.user.id):
            messages.error(request, "Вы уже оставляли отзыв на эту игру.")
        else:
            add_review(game_id, request.user.id, request.user.username, rating, text)
            messages.success(request, "Отзыв добавлен!")

    return redirect("game_detail", game_id=game_id)


# ────────────────────────────────────────────────────────────
# КОРЗИНА
# ────────────────────────────────────────────────────────────

@login_required
def cart_view(request):
    """Страница корзины текущего пользователя."""
    cart = _get_or_create_cart(request.user)
    return render(request, "store/cart.html", {"cart": cart, "items": cart.items.all()})


@login_required
def add_to_cart(request, game_id: str):
    """Добавить игру в корзину или увеличить количество."""
    game = get_game_by_id(game_id)
    if not game:
        messages.error(request, "Игра не найдена.")
        return redirect("catalog")

    cart = _get_or_create_cart(request.user)
    item, created = CartItem.objects.get_or_create(
        cart=cart,
        game_id=game_id,
        defaults={
            "game_title": game["title"],
            "game_price": game["price"],
            "quantity":   1,
        },
    )
    if not created:
        item.quantity += 1
        item.save()
        messages.info(request, f'Количество «{game["title"]}» увеличено.')
    else:
        messages.success(request, f'«{game["title"]}» добавлена в корзину!')

    return redirect(request.META.get("HTTP_REFERER", "catalog"))


@login_required
def remove_from_cart(request, item_id: int):
    """Удалить позицию из корзины."""
    item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
    item.delete()
    messages.success(request, "Игра удалена из корзины.")
    return redirect("cart")


@login_required
def update_cart(request, item_id: int):
    """Обновить количество позиции (quantity ≤ 0 удаляет позицию)."""
    item     = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
    quantity = int(request.POST.get("quantity", 1))
    if quantity <= 0:
        item.delete()
    else:
        item.quantity = quantity
        item.save()
    return redirect("cart")


# ────────────────────────────────────────────────────────────
# ЗАКАЗЫ
# ────────────────────────────────────────────────────────────

@login_required
def checkout(request):
    """Оформление заказа."""
    cart  = _get_or_create_cart(request.user)
    items = cart.items.all()

    if not items.exists():
        messages.error(request, "Ваша корзина пуста.")
        return redirect("cart")

    if request.method == "POST":
        full_name = request.POST.get("full_name", "").strip()
        email     = request.POST.get("email", "").strip()
        phone     = request.POST.get("phone", "").strip()
        address   = request.POST.get("address", "").strip()

        if not all([full_name, email, phone, address]):
            messages.error(request, "Заполните все поля формы.")
        else:
            order = Order.objects.create(
                user=request.user,
                total_price=cart.get_total(),
                full_name=full_name,
                email=email,
                phone=phone,
                address=address,
                status="paid",  # симуляция оплаты
            )
            OrderItem.objects.bulk_create([
                OrderItem(
                    order=order,
                    game_id=item.game_id,
                    game_title=item.game_title,
                    price=item.game_price,
                    quantity=item.quantity,
                )
                for item in items
            ])
            items.delete()
            messages.success(request, f"Заказ #{order.id} успешно оформлен!")
            return redirect("order_detail", order_id=order.id)

    profile = getattr(request.user, "profile", None)
    return render(request, "store/checkout.html", {
        "cart":    cart,
        "items":   items,
        "profile": profile,
    })


@login_required
def order_list(request):
    """Список всех заказов текущего пользователя."""
    orders = Order.objects.filter(user=request.user).prefetch_related("items")
    return render(request, "store/order_list.html", {"orders": orders})


@login_required
def order_detail(request, order_id: int):
    """Подробная информация о заказе."""
    order = get_object_or_404(Order, id=order_id, user=request.user)
    return render(request, "store/order_detail.html", {"order": order})
