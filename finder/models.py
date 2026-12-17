from io import BytesIO
from urllib.parse import urlsplit
from uuid import uuid4

from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.validators import RegexValidator
from django.db import models
from PIL import Image, ImageDraw, ImageFont


def validate_github(value):
    url = urlsplit(value)
    if url.scheme not in ('http', 'https') or url.hostname not in ('github.com', 'www.github.com'):
        raise ValidationError('Укажите ссылку на GitHub.')


def initial_avatar(name):
    image = Image.new('RGB', (240, 240), '#d0e6f4')
    font = ImageFont.truetype(str(next((settings.BASE_DIR / 'static/fonts').glob('*.otf'))), 140)
    ImageDraw.Draw(image).text((120, 120), name[:1].upper(), '#23435f', font, anchor='mm')
    buffer = BytesIO()
    image.save(buffer, 'PNG')
    return ContentFile(buffer.getvalue(), name=f'{uuid4().hex}.png')


class Skill(models.Model):
    name = models.CharField(max_length=124, unique=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **fields):
        if not email:
            raise ValueError('Укажите email')
        user = self.model(email=self.normalize_email(email), **fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **fields):
        return self.create_user(email, password, **dict(fields, is_staff=True, is_superuser=True))


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(unique=True)
    name = models.CharField('Имя', max_length=124)
    surname = models.CharField('Фамилия', max_length=124)
    avatar = models.ImageField(upload_to='avatars/', blank=True)
    phone = models.CharField('Телефон', max_length=12, unique=True, null=True, blank=True,
                             validators=[RegexValidator(r'^(8|\+7)[0-9]{10}$', 'Неверный номер')])
    github_url = models.URLField('Ссылка на GitHub', blank=True, validators=[validate_github])
    about = models.TextField('О себе', max_length=256, blank=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    favorites = models.ManyToManyField('Project', related_name='interested_users', blank=True)
    skills = models.ManyToManyField(Skill, related_name='users', blank=True)

    objects = UserManager()
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['name', 'surname']

    def normalize_phone(self):
        if not self.phone:
            self.phone = None
        elif self.phone.startswith('8'):
            self.phone = '+7' + self.phone[1:]

    def clean(self):
        super().clean()
        self.normalize_phone()

    def save(self, *args, **kwargs):
        self.normalize_phone()
        if not self.avatar:
            self.avatar = initial_avatar(self.name)
        super().save(*args, **kwargs)


class Project(models.Model):
    name = models.CharField('Название проекта', max_length=200)
    description = models.TextField('Описание проекта', blank=True)
    owner = models.ForeignKey(User, models.CASCADE, related_name='owned_projects')
    created_at = models.DateTimeField(auto_now_add=True)
    github_url = models.URLField('Ссылка на GitHub', blank=True, validators=[validate_github])
    status = models.CharField('Статус', max_length=6, default='open',
                              choices=[('open', 'Открыт'), ('closed', 'Закрыт')])
    participants = models.ManyToManyField(User, related_name='participated_projects', blank=True)
    skills = models.ManyToManyField(Skill, related_name='projects', blank=True)

    class Meta:
        ordering = ['-created_at', '-pk']

    def __str__(self):
        return self.name
