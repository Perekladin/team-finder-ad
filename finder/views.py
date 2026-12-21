import json
from http import HTTPStatus

from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Exists, OuterRef, Prefetch
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST

from . import constants
from .forms import LoginForm, ProfileForm, ProjectForm, RegisterForm
from .models import Project, Skill, User


def handle_authentication(request, register=False):
    form_class = RegisterForm if register else LoginForm
    form = form_class(request.POST if request.method == "POST" else None)
    if not form.is_valid():
        template = "users/register.html" if register else "users/login.html"
        return render(request, template, {"form": form})
    if register:
        form.save()
        return redirect("users:login")
    login(request, form.user)
    return redirect("projects")


def sign_out(request):
    logout(request)
    return redirect("projects")


@login_required
def edit_profile(request, password=False):
    data = request.POST if request.method == "POST" else None
    if password:
        form = PasswordChangeForm(request.user, data)
        template = "users/change_password.html"
    else:
        if data is not None and "email" not in data:
            data = data.copy()
            data["email"] = request.user.email
        form = ProfileForm(data, request.FILES or None, instance=request.user)
        template = "users/edit_profile.html"
    if not form.is_valid():
        return render(request, template, {"form": form})
    user = form.save()
    if password:
        update_session_auth_hash(request, user)
    return redirect("users:detail", pk=user.pk)


@ensure_csrf_cookie
def show_profile(request, pk):
    owned = Project.objects.annotate_member_count()
    users = User.objects.prefetch_related(Prefetch("owned_projects", queryset=owned))
    return render(request, "users/user-details.html", {"user": get_object_or_404(users, pk=pk)})


def paginate(queryset, page):
    return Paginator(queryset, constants.PAGE_SIZE).get_page(page)


def render_listing(request, items, key, template, active_filter=None):
    skill = request.GET.get("skill")
    if skill:
        items = items.filter(skills__name=skill)
    query = request.GET.copy()
    query.pop("page", None)
    return render(
        request,
        template,
        {
            key: items,
            "page_obj": paginate(items, request.GET.get("page", constants.FIRST_PAGE)),
            "query_prefix": query.urlencode() + "&" if query else "",
            "active_filter": active_filter,
            "active_skill": skill,
            "all_skills": Skill.objects.values_list("name", flat=True),
        },
    )


def list_users(request):
    people = User.objects.all()
    active = None
    if request.user.is_authenticated:
        active = request.GET.get("filter")
        if active in constants.USER_FILTERS:
            people = people.filter(**{constants.USER_FILTERS[active]: request.user}).distinct()
    return render_listing(request, people, "participants", "users/participants.html", active)


def get_projects_for_user(user):
    items = Project.objects.annotate_member_count().select_related("owner")
    if user.is_authenticated:
        items = items.annotate(favorited=Exists(user.favorites.filter(pk=OuterRef("pk"))))
    return items


@ensure_csrf_cookie
def list_projects(request):
    return render_listing(
        request, get_projects_for_user(request.user), "projects", "projects/project_list.html"
    )


@login_required
@ensure_csrf_cookie
def list_favorites(request):
    items = get_projects_for_user(request.user).filter(interested_users=request.user)
    return render(request, "projects/favorite_projects.html", {"projects": items})


@ensure_csrf_cookie
def show_project(request, pk):
    project = get_object_or_404(
        get_projects_for_user(request.user).prefetch_related("participants"), pk=pk
    )
    return render(request, "projects/project-details.html", {"project": project})


def get_owned_project(user, pk):
    project = get_object_or_404(Project, pk=pk)
    if project.owner_id != user.pk:
        raise PermissionDenied
    return project


@login_required
@transaction.atomic
def edit_project(request, pk=None):
    project = get_owned_project(request.user, pk) if pk else Project(owner=request.user)
    form = ProjectForm(request.POST if request.method == "POST" else None, instance=project)
    if not form.is_valid():
        context = {"form": form, "is_edit": pk is not None}
        return render(request, "projects/create-project.html", context)
    form.save()
    project.participants.add(request.user)
    return redirect("detail", pk=project.pk)


@login_required
@require_POST
@transaction.atomic
def handle_project_action(request, pk, action):
    project = get_object_or_404(Project.objects.select_for_update(), pk=pk)
    owner = request.user.pk == project.owner_id
    if action == "complete":
        if not owner:
            raise PermissionDenied
        if project.status != Project.Status.OPEN:
            return JsonResponse({"status": Project.Status.CLOSED}, status=HTTPStatus.BAD_REQUEST)
        project.status = Project.Status.CLOSED
        project.save(update_fields=["status"])
        return JsonResponse({"status": "ok", "project_status": project.status})

    if action == "participant":
        if owner or project.status != Project.Status.OPEN:
            raise PermissionDenied
        relation = project.participants
    else:
        relation = project.interested_users
    adding = not relation.filter(pk=request.user.pk).exists()
    if adding:
        relation.add(request.user)
    else:
        relation.remove(request.user)
    return JsonResponse({"status": "ok", action: adding})


def suggest_skills(request):
    skills = Skill.objects.filter(name__istartswith=request.GET.get("q", "").strip())
    return JsonResponse(list(skills.values("id", "name")[: constants.SUGGESTION_LIMIT]), safe=False)


@login_required
@require_POST
@transaction.atomic
def update_skills(request, pk, skill_id=None, project=False):
    if project:
        target = get_owned_project(request.user, pk)
    elif pk == request.user.pk:
        target = request.user
    else:
        raise PermissionDenied
    if skill_id is not None:
        skill = get_object_or_404(target.skills, pk=skill_id)
        target.skills.remove(skill)
        return JsonResponse({"removed": True})

    created = False
    try:
        data = request.POST
        if request.content_type == "application/json":
            data = json.loads(request.body)
        if not isinstance(data, dict):
            raise TypeError
        if "skill_id" in data:
            skill = get_object_or_404(Skill, pk=int(data["skill_id"]))
        else:
            name = data.get("name")
            if (
                not isinstance(name, str)
                or not 1 <= len(name.strip()) <= constants.SKILL_MAX_LENGTH
            ):
                raise ValueError
            skill, created = Skill.objects.get_or_create(name=name.strip())
    except (ValueError, TypeError):
        return JsonResponse({"error": "Некорректный навык"}, status=HTTPStatus.BAD_REQUEST)
    added = not target.skills.filter(pk=skill.pk).exists()
    target.skills.add(skill)
    return JsonResponse(
        {
            "skill_id": skill.pk,
            "id": skill.pk,
            "name": skill.name,
            "created": created,
            "added": added,
        }
    )
