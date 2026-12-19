AVATAR_SIZE = 240
AVATAR_FONT_SIZE = 140
AVATAR_BACKGROUND = "#d0e6f4"
AVATAR_FOREGROUND = "#23435f"
NAME_MAX_LENGTH = 124
SKILL_MAX_LENGTH = 124
PHONE_MAX_LENGTH = 12
ABOUT_MAX_LENGTH = 256
PROJECT_NAME_MAX_LENGTH = 200
PAGE_SIZE = 12
FIRST_PAGE = 1
SUGGESTION_LIMIT = 10

USER_FILTERS = {
    "owners-of-favorite-projects": "owned_projects__interested_users",
    "owners-of-participating-projects": "owned_projects__participants",
    "interested-in-my-projects": "favorites__owner",
    "participants-of-my-projects": "participated_projects__owner",
}
