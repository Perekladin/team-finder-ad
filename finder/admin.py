from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import AdminUserCreationForm
from django.db.models import Count

from .models import Project, Skill, User


class CreateUser(AdminUserCreationForm):
    class Meta(AdminUserCreationForm.Meta):
        model = User
        fields = ("email", "name", "surname")


@admin.register(User)
class AccountAdmin(UserAdmin):
    add_form = CreateUser
    ordering = User._meta.ordering
    list_filter = ("is_active", "is_staff", "is_superuser", "skills")
    filter_horizontal = ("groups", "user_permissions", "skills", "favorites")
    list_display = ("email", "name", "surname", "is_active", "is_staff")
    search_fields = ("email", "name", "surname", "phone")
    fieldsets = (
        (
            None,
            {
                "fields": (
                    "email",
                    "password",
                    "name",
                    "surname",
                    "phone",
                    "about",
                    "github_url",
                    "avatar",
                    "skills",
                    "favorites",
                )
            },
        ),
        (
            "Права",
            {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")},
        ),
    )
    add_fieldsets = (
        (
            None,
            {"fields": ("email", "name", "surname", "usable_password", "password1", "password2")},
        ),
    )


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("name", "owner", "status", "created_at")
    search_fields = ("name", "description", "owner__email", "owner__name", "owner__surname")
    list_filter = ("status", "created_at", "skills")
    list_select_related = ("owner",)
    date_hierarchy = "created_at"
    autocomplete_fields = ("owner", "participants", "skills")
    readonly_fields = ("created_at",)


class SkillUsageFilter(admin.SimpleListFilter):
    title = "Использование"
    parameter_name = "usage"

    def lookups(self, request, model_admin):
        return [("users", "В профилях"), ("projects", "В проектах"), ("unused", "Не используется")]

    def queryset(self, request, queryset):
        if self.value() == "users":
            return queryset.filter(user_count__gt=0)
        if self.value() == "projects":
            return queryset.filter(project_count__gt=0)
        if self.value() == "unused":
            return queryset.filter(user_count=0, project_count=0)
        return queryset


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ("name", "get_user_count", "get_project_count")
    search_fields = ("name",)
    list_filter = (SkillUsageFilter,)

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .annotate(
                user_count=Count("users", distinct=True),
                project_count=Count("projects", distinct=True),
            )
        )

    @admin.display(description="Пользователи", ordering="user_count")
    def get_user_count(self, obj):
        return obj.user_count

    @admin.display(description="Проекты", ordering="project_count")
    def get_project_count(self, obj):
        return obj.project_count
