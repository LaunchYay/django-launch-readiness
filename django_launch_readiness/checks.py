"""System checks for what Django itself leaves alone. They run with `manage.py check --deploy` only."""
from django.apps import apps
from django.conf import settings
from django.core.checks import Warning, register
from django.db import DatabaseError
from django.template import TemplateDoesNotExist
from django.template.loader import get_template

TAG = "launch"


@register(TAG, deploy=True)
def error_pages(app_configs, **kwargs):
    out = []
    for name, number in (("404.html", "001"), ("500.html", "002")):
        try:
            get_template(name)
        except TemplateDoesNotExist:
            out.append(Warning(
                f"There is no {name} template.",
                hint="Visitors get Django's bare page instead, without a way back to your site.",
                id=f"launch.W{number}",
            ))
        except Exception:  # it is there; a mistake inside it is for the template check
            pass
    return out


@register(TAG, deploy=True)
def sender(app_configs, **kwargs):
    if settings.DEFAULT_FROM_EMAIL != "webmaster@localhost":
        return []
    return [Warning(
        "DEFAULT_FROM_EMAIL is still webmaster@localhost.",
        hint="Mails such as a password reset leave with this address and are mostly thrown away.",
        id="launch.W003",
    )]


@register(TAG, deploy=True)
def mail_goes_out(app_configs, **kwargs):
    # Django 6.1 moves this to settings.MAILERS; a missing name says nothing.
    backend = getattr(settings, "EMAIL_BACKEND", "") or ""
    if backend.rsplit(".", 2)[0] != "django.core.mail.backends" or ".smtp." in backend:
        return []
    return [Warning(
        f"EMAIL_BACKEND is {backend}: no mail reaches anybody.",
        hint="Good while you build. For a live site set one that sends.",
        id="launch.W004",
    )]


@register(TAG, deploy=True)
def site_name(app_configs, **kwargs):
    """django.contrib.sites starts with example.com, and sitemaps and mails go out with it."""
    if not apps.is_installed("django.contrib.sites"):
        return []
    from django.contrib.sites.models import Site
    number = getattr(settings, "SITE_ID", None)
    try:
        found = Site.objects.filter(pk=number) if number else Site.objects.all()
        wrong = [s.domain for s in found if s.domain == "example.com"]
    except DatabaseError:  # no database here, or not migrated yet: nothing to say
        return []
    if not wrong:
        return []
    return [Warning(
        "The site's domain in django.contrib.sites is still example.com.",
        hint="It ends up in your sitemap and in mails. Change it in the admin, under Sites.",
        id="launch.W005",
    )]
