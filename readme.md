# TeamFinder

Сервис поиска команды для pet-проектов. Для локального запуска нужны Python 3.12 и Docker Compose. Проверено на PostgreSQL 16.

## Запуск для ревьюера

В корне репозитория выполните

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env_example .env
```

В Linux и macOS используйте `source venv/bin/activate` и `cp .env_example .env`.
Если файл `.env` уже настроен, сохраните его. Перед первым запуском задайте собственные DJANGO_SECRET_KEY и POSTGRES_PASSWORD. Сгенерировать случайное значение можно командой `python -c "import secrets; print(secrets.token_hex(40))"`.

Параметр TASK_VERSION выбирает интерфейс. После изменения перезапустите Django.

| Значение | Возможности |
| --- | --- |
| 1 (по умолчанию) | Избранное и четыре фильтра пользователей |
| 2 | Навыки участников и фильтрация пользователей |
| 3 | Необходимые навыки и фильтрация проектов |

Запустите Docker Desktop и выполните команды ниже. Перед миграциями дождитесь ответа `accepting connections` от pg_isready.

```sh
docker compose up -d
docker compose exec db pg_isready -U team_finder
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Откройте [TeamFinder](http://127.0.0.1:8000/). Команда seed_demo создаёт три профиля без паролей, проекты и навыки. Существующие аккаунты пропускаются. Для проверки зарегистрируйте свой аккаунт. Чтобы войти от имени автора демопроекта, задайте пароль через `python manage.py changepassword anna@example.org`.

Для управления пользователями и проектами выполните `python manage.py createsuperuser` и откройте [админку](http://127.0.0.1:8000/admin/).

## Проверка и остановка

В ALLOWED_HOSTS перечислите разрешённые имена хостов через запятую без схемы и порта. При DJANGO_DEBUG=False настройте раздачу статики и медиа через веб-сервер.

Остановите сервер сочетанием Ctrl+C, затем выполните `docker compose down`. PostgreSQL хранит данные в томе postgres_data. Порт хоста задаётся POSTGRES_PORT (по умолчанию 5436). Аватары сохраняются в media/avatars.

## Решения по заданию

После регистрации открывается форма входа согласно чек-листу. Телефон можно не указывать при регистрации. Номера с начальной восьмёркой сохраняются с +7. Общая схема базы поддерживает все три интерфейса без повторных миграций. Связи с навыками реализованы через ManyToManyField, поскольку у каждого участника и проекта может быть несколько навыков. Ответ добавления навыка включает id и name для готового JavaScript.

Настройки с DJANGO_DEBUG=True предназначены для локальной разработки.
