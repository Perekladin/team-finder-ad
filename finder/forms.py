from typing import ClassVar

from django import forms
from django.contrib.auth import authenticate, password_validation

from .models import Project, User


class RegisterForm(forms.ModelForm):
    password = forms.CharField(label="Пароль", widget=forms.PasswordInput, strip=False)

    class Meta:
        model = User
        fields = ("name", "surname", "email", "password")

    def clean_password(self):
        password = self.cleaned_data["password"]
        password_validation.validate_password(password)
        return password

    def save(self, commit=True):
        self.instance.set_password(self.cleaned_data["password"])
        return super().save(commit)


class LoginForm(forms.Form):
    email = forms.EmailField()
    password = forms.CharField(label="Пароль", widget=forms.PasswordInput, strip=False)

    def clean(self):
        data = super().clean()
        if self.errors:
            return data
        self.user = authenticate(**data)
        if not self.user:
            raise forms.ValidationError("Неверный имейл или пароль")
        return data


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ("name", "surname", "email", "avatar", "about", "phone", "github_url")
        widgets: ClassVar = {"avatar": forms.FileInput()}


class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = ("name", "description", "github_url", "status")
