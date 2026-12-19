from django.core.management.base import BaseCommand
from django.db import transaction

from finder.models import Project, Skill, User


class Command(BaseCommand):
    help = "Добавить демонстрационные профили и проекты"

    @transaction.atomic
    def handle(self, *args, **options):
        for email, name, surname, title, description, technology in [
            (
                "anna@example.org",
                "Анна",
                "Орлова",
                "Город пешком",
                "Ищем дизайнера для карты пешеходных маршрутов.",
                "Figma",
            ),
            (
                "max@example.org",
                "Максим",
                "Зайцев",
                "Книжный клуб",
                "Собираем команду для разработки сервиса обмена книгами.",
                "Django",
            ),
            (
                "vera@example.org",
                "Вера",
                "Петрова",
                "Музыка рядом",
                "Помогите собрать афишу местных концертов.",
                "JavaScript",
            ),
        ]:
            if User.objects.filter(email=email).exists():
                continue
            user = User.objects.create_user(email, name=name, surname=surname)
            project = Project.objects.create(owner=user, name=title, description=description)
            project.participants.add(user)
            skill, _ = Skill.objects.get_or_create(name=technology)
            user.skills.add(skill)
            project.skills.add(skill)
            self.stdout.write(title)
