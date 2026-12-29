import io
import json

from django.contrib.sites.models import Site
from django.core.checks import run_checks
from django.core.management import CommandError, call_command
from django.test import TransactionTestCase, override_settings


def ids():
    return sorted(w.id for w in run_checks(tags=["launch"], include_deployment_checks=True))


class Settings(TransactionTestCase):
    def setUp(self):
        Site.objects.update_or_create(pk=1, defaults={"domain": "example.com", "name": "example.com"})

    def test_a_new_project(self):
        with override_settings(EMAIL_BACKEND="django.core.mail.backends.console.EmailBackend"):
            self.assertEqual(ids(), [f"launch.W00{n}" for n in range(1, 6)])

    def test_mended(self):
        Site.objects.filter(pk=1).update(domain="pipework.test")
        pages = [("django.template.loaders.locmem.Loader", {"404.html": "Not here", "500.html": "Our fault"})]
        templates = [{"BACKEND": "django.template.backends.django.DjangoTemplates", "OPTIONS": {"loaders": pages}}]
        with override_settings(DEFAULT_FROM_EMAIL="hi@pipework.test", TEMPLATES=templates,
                               EMAIL_BACKEND="django.core.mail.backends.smtp.EmailBackend"):
            self.assertEqual(ids(), [])

    def test_only_with_deploy(self):
        self.assertEqual(run_checks(tags=["launch"]), [])


class Pages(TransactionTestCase):
    def run_it(self, *pages, **options):
        out, code = io.StringIO(), 0
        try:
            call_command("launch_check", *pages, stdout=out, as_json=True, **options)
        except CommandError as e:
            code = e.returncode
        return code, {f["page"]: {r["check"]: r for r in f["results"]} for f in json.loads(out.getvalue())}

    def test_noindex_left_behind(self):
        code, found = self.run_it("/hidden/")
        self.assertEqual(code, 1)
        self.assertTrue([r for r in found["/hidden/"].values() if r["level"] == "mend" and "noindex" in r["found"]], found)

    def test_broken_own_link(self):
        code, found = self.run_it("/broken/", "/")
        self.assertEqual(found["/broken/"]["own links"]["level"], "mend")
        self.assertIn("/nowhere/", found["/broken/"]["own links"]["found"])
        self.assertNotIn("localhost", found["/broken/"]["own links"]["found"])
        self.assertEqual(found["/"]["own links"]["level"], "ok")

    def test_says_why_a_page_fails(self):
        code, found = self.run_it("/fails/", "/")
        self.assertEqual(found["/fails/"]["error in a view"]["found"], "/fails/: ValueError: no plumber")
        self.assertNotIn("error in a view", found["/"])

    def test_reads_the_database(self):
        self.assertNotIn("unread", {r["level"] for r in self.run_it("/rows/")[1]["/rows/"].values()})

    def test_settings_come_back(self):
        from django.conf import settings
        self.run_it("/")
        self.assertNotIn("localhost", settings.ALLOWED_HOSTS)

    def test_not_a_page(self):
        with self.assertRaises(CommandError):
            call_command("launch_check", "pricing", stdout=io.StringIO())
