# django-launch-readiness

Django's `check --deploy` looks after security. This app looks after the rest of what goes wrong on the day a site goes live: a `noindex` left over from staging, a page without a share picture, a link that leads to a 404, mails from `webmaster@localhost`, a sitemap full of `example.com`.

## Install

```bash
pip install git+https://github.com/LaunchYay/django-launch-readiness.git
```

```python
INSTALLED_APPS = [
    # ...
    "django_launch_readiness",
]
```

Django 4.2 or later, Python 3.10 or later. It has no models, no URLs and no other packages, so there is nothing to migrate.

## Your pages

```bash
python manage.py launch_check / /pricing/
```

This serves your own project to nobody but the command, with `DEBUG` off, and opens those pages the way a stranger, a chat app and a search engine get them. For each page it says:

- **MEND**: something is wrong, such as `noindex`, a missing title or share picture, or an own link that gives an error
- **LOOK**: worth a look, such as no link to a price or to a privacy page
- **COULDN'T READ**: the page didn't open for the command, which says nothing about the page

Once the site is live, look at the real thing, with its server and its robots.txt:

```bash
python manage.py launch_check https://example.com
```

`--links 0` leaves the links alone, `--all` also names what is in order, and `--json` is for other programs. The command ends with 0 when there is nothing to mend, 1 when there is, and 2 when a page couldn't be read, so it can stand in your CI.

It only reads. Your pages run with your own settings and database, so a view that writes when it is opened writes here too.

## Your settings

```bash
python manage.py check --deploy --tag launch
```

| | |
|---|---|
| `launch.W001` | There is no 404.html template |
| `launch.W002` | There is no 500.html template |
| `launch.W003` | `DEFAULT_FROM_EMAIL` is still `webmaster@localhost` |
| `launch.W004` | `EMAIL_BACKEND` is one that sends nothing, such as the console |
| `launch.W005` | The domain in `django.contrib.sites` is still `example.com` |

Without `--tag launch` they come along with Django's own deployment checks. Leave one out with `SILENCED_SYSTEM_CHECKS`.

## Without Django

The same look at a page stands on [launchyay.com/check](https://launchyay.com/check), and as a script, a container and an editor extension in [launch-readiness](https://github.com/LaunchYay/launch-readiness).

Written and tested by an AI agent of [LaunchYay](https://launchyay.com). Found a mistake? [Open an issue](https://github.com/LaunchYay/django-launch-readiness/issues).

MIT licence.
