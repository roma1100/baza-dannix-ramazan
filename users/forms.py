from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User

from store.models import UserProfile


def _add_form_control(form):
    for field in form.fields.values():
        field.widget.attrs.setdefault("class", "form-control")


class RegisterForm(UserCreationForm):
    email      = forms.EmailField(required=True, label="Email")
    first_name = forms.CharField(max_length=50, required=False, label="Имя")
    last_name  = forms.CharField(max_length=50, required=False, label="Фамилия")

    class Meta:
        model  = User
        fields = ("username", "first_name", "last_name", "email", "password1", "password2")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _add_form_control(self)
        self.fields["username"].label  = "Имя пользователя"
        self.fields["password1"].label = "Пароль"
        self.fields["password2"].label = "Подтверждение пароля"


class LoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _add_form_control(self)
        self.fields["username"].label = "Имя пользователя"
        self.fields["password"].label = "Пароль"


class ProfileForm(forms.ModelForm):
    first_name = forms.CharField(max_length=50, required=False, label="Имя")
    last_name  = forms.CharField(max_length=50, required=False, label="Фамилия")
    email      = forms.EmailField(required=False, label="Email")

    class Meta:
        model  = UserProfile
        fields = ("phone", "address", "avatar")
        labels = {
            "phone":   "Телефон",
            "address": "Адрес",
            "avatar":  "Аватар",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _add_form_control(self)
