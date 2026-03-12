
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from store.models import Order, UserProfile

from .forms import LoginForm, ProfileForm, RegisterForm


def register_view(request):

    if request.user.is_authenticated:
        return redirect("index")

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            UserProfile.objects.create(user=user)
            login(request, user)
            messages.success(request, f"Добро пожаловать, {user.username}!")
            return redirect("index")
    else:
        form = RegisterForm()

    return render(request, "users/register.html", {"form": form})


def login_view(request):
    """Вход в систему."""
    if request.user.is_authenticated:
        return redirect("index")

    if request.method == "POST":
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            messages.success(request, f"Добро пожаловать, {form.get_user().username}!")
            return redirect(request.GET.get("next", "index"))
        messages.error(request, "Неверное имя пользователя или пароль.")
    else:
        form = LoginForm(request)

    return render(request, "users/login.html", {"form": form})


def logout_view(request):
    """Выход из системы."""
    logout(request)
    messages.info(request, "Вы вышли из системы.")
    return redirect("index")


@login_required
def profile_view(request):
    """Просмотр и редактирование профиля пользователя."""
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    recent_orders = Order.objects.filter(user=request.user).order_by("-created_at")[:5]

    if request.method == "POST":
        form = ProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            request.user.first_name = form.cleaned_data.get("first_name", "")
            request.user.last_name  = form.cleaned_data.get("last_name", "")
            request.user.email      = form.cleaned_data.get("email", "")
            request.user.save()
            form.save()
            messages.success(request, "Профиль обновлён.")
            return redirect("profile")
    else:
        form = ProfileForm(
            instance=profile,
            initial={
                "first_name": request.user.first_name,
                "last_name":  request.user.last_name,
                "email":      request.user.email,
            },
        )

    return render(request, "users/profile.html", {
        "form":   form,
        "orders": recent_orders,
    })
