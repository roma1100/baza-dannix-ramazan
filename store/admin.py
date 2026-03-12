
from django.contrib import admin

from .models import Cart, CartItem, Order, OrderItem, UserProfile


class CartItemInline(admin.TabularInline):
    model = CartItem
    extra = 0


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ("user", "get_items_count", "get_total", "created_at")
    inlines      = [CartItemInline]


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display   = ("id", "user", "status", "total_price", "created_at")
    list_filter    = ("status",)
    search_fields  = ("user__username", "full_name", "email")
    inlines        = [OrderItemInline]


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "phone")
