from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

from finder import views


def skill_urls(project=False):
    options = {"project": project}
    return [
        path("skills/", views.suggestions),
        path("<int:pk>/skills/add", views.skills, options),
        path("<int:pk>/skills/add/", views.skills, options),
        path("<int:pk>/skills/<int:skill_id>/remove/", views.skills, options),
    ]


users = [
    path("register/", views.account, {"register": True}, name="register"),
    path("login/", views.account, name="login"),
    path("logout/", views.sign_out),
    path("edit-profile/", views.edit_profile),
    path("change-password/", views.edit_profile, {"password": True}),
    path("list/", views.participants),
    path("<int:pk>/", views.profile, name="detail"),
    *skill_urls(),
]

projects = [
    path("list/", views.projects, name="projects"),
    path("favorites/", views.favorites),
    path("create-project/", views.edit_project),
    path("<int:pk>/", views.detail, name="detail"),
    path("<int:pk>/edit/", views.edit_project),
    path("<int:pk>/complete/", views.project_action, {"action": "complete"}),
    path("<int:pk>/toggle-favorite/", views.project_action, {"action": "favorited"}),
    path("<int:pk>/toggle-participate/", views.project_action, {"action": "participant"}),
    path("<int:pk>/toggle-participate", views.project_action, {"action": "participant"}),
    *skill_urls(True),
]

urlpatterns = [
    path("", RedirectView.as_view(pattern_name="projects")),
    path("admin/", admin.site.urls),
    path("users/", include((users, "users"))),
    path("project/list/", views.projects),
    path("projects/", include(projects)),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
