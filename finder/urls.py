from django.urls import include, path
from django.views.generic import RedirectView

from . import views


def build_skill_urls(project=False):
    options = {"project": project}
    return [
        path("skills/", views.suggest_skills),
        path("<int:pk>/skills/add", views.update_skills, options),
        path("<int:pk>/skills/add/", views.update_skills, options),
        path("<int:pk>/skills/<int:skill_id>/remove/", views.update_skills, options),
    ]


users = [
    path("register/", views.handle_authentication, {"register": True}, name="register"),
    path("login/", views.handle_authentication, name="login"),
    path("logout/", views.sign_out),
    path("edit-profile/", views.edit_profile),
    path("change-password/", views.edit_profile, {"password": True}),
    path("list/", views.list_users),
    path("<int:pk>/", views.show_profile, name="detail"),
    *build_skill_urls(),
]

projects = [
    path("list/", views.list_projects, name="projects"),
    path("favorites/", views.list_favorites),
    path("create-project/", views.edit_project),
    path("<int:pk>/", views.show_project, name="detail"),
    path("<int:pk>/edit/", views.edit_project),
    path("<int:pk>/complete/", views.handle_project_action, {"action": "complete"}),
    path("<int:pk>/toggle-favorite/", views.handle_project_action, {"action": "favorited"}),
    path("<int:pk>/toggle-participate/", views.handle_project_action, {"action": "participant"}),
    path("<int:pk>/toggle-participate", views.handle_project_action, {"action": "participant"}),
    *build_skill_urls(True),
]

urlpatterns = [
    path("", RedirectView.as_view(pattern_name="projects")),
    path("users/", include((users, "users"))),
    path("project/list/", views.list_projects),
    path("projects/", include(projects)),
]
