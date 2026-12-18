from django import template
from django.contrib.auth.base_user import AbstractBaseUser

register = template.Library()


@register.filter
def user_initials(user: AbstractBaseUser) -> str:
    """Return two-letter uppercase initials for the given user."""
    first_name = getattr(user, "first_name", "").strip()
    last_name = getattr(user, "last_name", "").strip()
    if first_name and last_name:
        return f"{first_name[0]}{last_name[0]}".upper()
    if first_name:
        return first_name[:2].upper()
    if last_name:
        return last_name[:2].upper()
    username = user.get_username().strip()
    return username[:2].upper()
