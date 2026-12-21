from io import BytesIO
from typing import ClassVar
from urllib.parse import urlsplit
from uuid import uuid4

from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.validators import RegexValidator
from django.db import models
from PIL import Image, ImageDraw, ImageFont

from . import constants


def validate_github(value):
    url = urlsplit(value)
    if url.scheme not in ("http", "https") or url.hostname not in ("github.com", "www.github.com"):
        raise ValidationError("Укажите ссылку на GitHub.")


def generate_initial_avatar(name):
    image = Image.new("RGB", (constants.AVATAR_SIZE,) * 2, constants.AVATAR_BACKGROUND)
    font = ImageFont.truetype(
        str(next((settings.BASE_DIR / "static/fonts").glob("*.otf"))), constants.AVATAR_FONT_SIZE
    )
    ImageDraw.Draw(image).text(
        (constants.AVATAR_SIZE // 2,) * 2,
        name[:1].upper(),
        constants.AVATAR_FOREGROUND,
        font,
        anchor="mm",
    )
    buffer = BytesIO()
    image.save(buffer, "PNG")
    return ContentFile(buffer.getvalue(), name=f"{uuid4().hex}.png")


class Skill(models.Model):
    name = models.CharField("Название навыка", max_length=constants.SKILL_MAX_LENGTH, unique=True)

    class Meta:
        ordering: ClassVar = ["name"]
        verbose_name = "навык"
        verbose_name_plural = "навыки"

    def __str__(self):
        return self.name


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **fields):
        if not email:
            raise ValueError("Укажите email")
        user = self.model(email=self.normalize_email(email), **fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **fields):
        return self.create_user(email, password, **dict(fields, is_staff=True, is_superuser=True))


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField("Электронная почта", unique=True)
    name = models.CharField("Имя", max_length=constants.NAME_MAX_LENGTH)
    surname = models.CharField("Фамилия", max_length=constants.NAME_MAX_LENGTH)
    avatar = models.ImageField("Аватар", default="", upload_to="avatars/", blank=True)
    phone = models.CharField(
        "Телефон",
        max_length=constants.PHONE_MAX_LENGTH,
        default="",
        blank=True,
        validators=[RegexValidator(r"^(8|\+7)[0-9]{10}$", "Неверный номер")],
    )
    github_url = models.URLField(
        "Ссылка на GitHub", blank=True, default="", validators=[validate_github]
    )
    about = models.TextField(
        "О себе", max_length=constants.ABOUT_MAX_LENGTH, default="", blank=True
    )
    is_active = models.BooleanField("Активен", default=True)
    is_staff = models.BooleanField("Доступ к админке", default=False)
    favorites = models.ManyToManyField(
        "Project", verbose_name="Избранные проекты", related_name="interested_users", blank=True
    )
    skills = models.ManyToManyField(Skill, verbose_name="Навыки", related_name="users", blank=True)

    objects = UserManager()
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS: ClassVar = ["name", "surname"]

    class Meta:
        ordering: ClassVar = ["-pk"]
        verbose_name = "пользователь"
        verbose_name_plural = "пользователи"
        constraints: ClassVar = [
            models.UniqueConstraint(
                fields=["phone"],
                condition=~models.Q(phone=""),
                name="unique_nonempty_phone",
                violation_error_message="Этот телефон уже используется.",
            )
        ]

    def __str__(self):
        return f"{self.name} {self.surname} ({self.email})"

    def save(self, *args, **kwargs):
        self.normalize_phone()
        if not self.avatar:
            self.avatar = generate_initial_avatar(self.name)
        super().save(*args, **kwargs)

    def clean(self):
        super().clean()
        self.normalize_phone()
        if self.phone and User.objects.exclude(pk=self.pk).filter(phone=self.phone).exists():
            raise ValidationError({"phone": "Этот телефон уже используется."})

    def normalize_phone(self):
        if not self.phone:
            self.phone = ""
        elif self.phone.startswith("8"):
            self.phone = "+7" + self.phone[1:]


class ProjectQuerySet(models.QuerySet):
    def annotate_member_count(self):
        return self.annotate(member_count=models.Count("participants")).order_by(
            *self.model._meta.ordering
        )


class Project(models.Model):
    class Status(models.TextChoices):
        OPEN = "open", "Открыт"
        CLOSED = "closed", "Закрыт"

    name = models.CharField("Название проекта", max_length=constants.PROJECT_NAME_MAX_LENGTH)
    description = models.TextField("Описание проекта", blank=True, default="")
    owner = models.ForeignKey(
        User, models.CASCADE, verbose_name="Автор", related_name="owned_projects"
    )
    created_at = models.DateTimeField("Дата создания", auto_now_add=True)
    github_url = models.URLField(
        "Ссылка на GitHub", blank=True, default="", validators=[validate_github]
    )
    status = models.CharField(
        "Статус",
        max_length=max(map(len, Status.values)),
        default=Status.OPEN,
        choices=Status.choices,
    )
    participants = models.ManyToManyField(
        User, verbose_name="Участники", related_name="participated_projects", blank=True
    )
    skills = models.ManyToManyField(
        Skill, verbose_name="Необходимые навыки", related_name="projects", blank=True
    )

    objects = ProjectQuerySet.as_manager()

    class Meta:
        ordering: ClassVar = ["-created_at", "-pk"]
        verbose_name = "проект"
        verbose_name_plural = "проекты"

    def __str__(self):
        return self.name
