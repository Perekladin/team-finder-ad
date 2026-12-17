from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import AdminUserCreationForm

from .models import Project, Skill, User


class CreateUser(AdminUserCreationForm):
    class Meta(AdminUserCreationForm.Meta):
        model = User
        fields = ('email', 'name', 'surname')


@admin.register(User)
class AccountAdmin(UserAdmin):
    add_form = CreateUser
    ordering = ('email',)
    list_display = ('email', 'name', 'surname', 'is_active', 'is_staff')
    search_fields = ('email', 'name', 'surname')
    fieldsets = (
        (None, {'fields': ('email', 'password', 'name', 'surname', 'phone', 'about',
                           'github_url', 'avatar', 'skills', 'favorites')}),
        ('Права', {'fields': ('is_active', 'is_staff', 'is_superuser',
                              'groups', 'user_permissions')}),
    )
    add_fieldsets = ((None, {'fields': ('email', 'name', 'surname', 'usable_password',
                                        'password1', 'password2')}),)


admin.site.register([Project, Skill])
