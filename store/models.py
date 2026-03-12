"""
SQLite-модели: корзина, заказы, профиль пользователя.

Игры хранятся в MongoDB — здесь только ссылка по game_id (строка ObjectId).
"""
from django.contrib.auth.models import User
from django.db import models


class Cart(models.Model):
    """Корзина пользователя (один-к-одному с User)."""

    user       = models.OneToOneField(User, on_delete=models.CASCADE, related_name="cart")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"Корзина пользователя {self.user.username}"

    def get_total(self):
        return sum(item.get_subtotal() for item in self.items.all())

    def get_items_count(self) -> int:
        return self.items.count()


class CartItem(models.Model):
    """Позиция в корзине. game_id ссылается на документ MongoDB."""

    cart       = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name="items")
    game_id    = models.CharField(max_length=24)       # MongoDB ObjectId
    game_title = models.CharField(max_length=200)      # денормализация для быстрого отображения
    game_price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity   = models.PositiveIntegerField(default=1)
    added_at   = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("cart", "game_id")

    def __str__(self) -> str:
        return f"{self.game_title} ×{self.quantity}"

    def get_subtotal(self):
        return self.game_price * self.quantity


class Order(models.Model):


    class Status(models.TextChoices):
        PENDING    = "pending",    "Ожидает оплаты"
        PAID       = "paid",       "Оплачен"
        PROCESSING = "processing", "В обработке"
        SHIPPED    = "shipped",    "Отправлен"
        DELIVERED  = "delivered",  "Доставлен"
        CANCELLED  = "cancelled",  "Отменён"

    user        = models.ForeignKey(User, on_delete=models.CASCADE, related_name="orders")
    status      = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    total_price = models.DecimalField(max_digits=10, decimal_places=2)
    created_at  = models.DateTimeField(auto_now_add=True)
    updated_at  = models.DateTimeField(auto_now=True)

    # Данные доставки
    full_name = models.CharField(max_length=200)
    email     = models.EmailField()
    phone     = models.CharField(max_length=20)
    address   = models.TextField()

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Заказ #{self.id} от {self.user.username}"


class OrderItem(models.Model):
    """Позиция в заказе."""

    order      = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    game_id    = models.CharField(max_length=24)
    game_title = models.CharField(max_length=200)
    price      = models.DecimalField(max_digits=10, decimal_places=2)
    quantity   = models.PositiveIntegerField(default=1)

    def __str__(self) -> str:
        return f"{self.game_title} ×{self.quantity}"

    def get_subtotal(self):
        return self.price * self.quantity


class UserProfile(models.Model):
    """Дополнительные поля профиля пользователя."""

    user    = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    avatar  = models.ImageField(upload_to="avatars/", blank=True, null=True)
    phone   = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)

    def __str__(self) -> str:
        return f"Профиль {self.user.username}"
