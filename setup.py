

import os
import subprocess
import sys


os.environ.setdefault("DJANGO_SETTINGS_MODULE", "gameshop.settings")

SEP = "=" * 60


def run(cmd: str) -> None:
    """Выполнить команду и завершить скрипт при ошибке."""
    print(f"\n>>> {cmd}")
    result = subprocess.run(cmd, shell=True)
    if result.returncode != 0:
        print("ОШИБКА при выполнении команды!")
        sys.exit(1)


print(SEP)
print("  GameShop — Настройка проекта")
print(SEP)

run("python manage.py makemigrations")
run("python manage.py migrate")


import django
django.setup()


print("\n>>> Заполняем MongoDB тестовыми играми...")
from store.mongo_services import seed_games  # noqa: E402

seed_games()
print("MongoDB заполнена!")

# ── 4. Суперпользователь ────────────────────────────────────
print("\n>>> Создаём суперпользователя (admin/admin123)...")
from django.contrib.auth.models import User  # noqa: E402
from store.models import UserProfile          # noqa: E402

if not User.objects.filter(username="admin").exists():
    admin = User.objects.create_superuser("admin", "admin@gameshop.ru", "admin123")
    UserProfile.objects.create(user=admin)
    print("Суперпользователь admin создан (пароль: admin123)")
else:
    print("Суперпользователь уже существует, пропускаем.")

# ── Итог ─────────────────────────────────────────────────────
print(f"\n{SEP}")
print("  Настройка завершена!")
print(SEP)
print("\nЗапустите сервер:")
print("  python manage.py runserver")
print("\nОткройте браузер:")
print("  http://127.0.0.1:8000        — Сайт")
print("  http://127.0.0.1:8000/admin  — Панель администратора")
print("\nДанные администратора:")
print("  Логин:  admin")
print("  Пароль: admin123")
print(SEP)
