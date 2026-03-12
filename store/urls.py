from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('catalog/', views.catalog, name='catalog'),
    path('game/<str:game_id>/', views.game_detail, name='game_detail'),
    path('search/', views.search, name='search'),
    path('game/<str:game_id>/review/', views.add_review_view, name='add_review'),

    # Корзина
    path('cart/', views.cart_view, name='cart'),
    path('cart/add/<str:game_id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/remove/<int:item_id>/', views.remove_from_cart, name='remove_from_cart'),
    path('cart/update/<int:item_id>/', views.update_cart, name='update_cart'),

    # Заказы
    path('checkout/', views.checkout, name='checkout'),
    path('orders/', views.order_list, name='order_list'),
    path('orders/<int:order_id>/', views.order_detail, name='order_detail'),
]
