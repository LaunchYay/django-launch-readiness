import json
import re
import sys

from django.core.management.base import BaseCommand, CommandError
from django.core.signals import got_request_exception

from ...check_page import look

WORDS = (("unread", "COULDN'T READ"), ("mend", "MEND "), ("look", "LOOK "), ("ok", "OK   "))


class Command(BaseCommand):
    help = (
        "Looks at pages the way a stranger, a chat app and a search engine get them. "
        "Give paths (/ /pricing/) to look at this project before it goes live, "
        "or full addresses to look at a site that is live."
    )
    requires_system_checks = []

    def add_arguments(self, parser):
        parser.add_argument("page", nargs="*", default=["/"], help="paths such as /pricing/, or https:// addresses (default: /)")
        parser.add_argument("--links", type=int, default=25, metavar="N", help="open at most N own links per page (25)")
        parser.add_argument("--json", action="store_true", dest="as_json", help="print JSON")
        parser.add_argument("--all", action="store_true", help="also say what is in order")

    def handle(self, *args, **options):
        pages = options["page"] or ["/"]
        for p in pages:
            if not re.match(r"/|https?://", p):
                raise CommandError(f"{p!r} is no path and no address: begin it with / or https://")
        found, unread = [], False
        with Here(any(p.startswith("/") for p in pages)) as here:
            for p in pages:
                here.errors.clear()
                results, read = look(here.url + p if p.startswith("/") else p, options["links"])
                unread = unread or not read
                if p.startswith("/"):  # the address is that of this command, not of the site
                    results = [dict(r, found=r["found"].replace(here.url, "")) for r in results]
                    results += [{"level": "mend", "check": "error in a view", "found": e} for e in here.errors]
                found.append({"page": p, "results": results})
        if options["as_json"]:
            self.stdout.write(json.dumps(found, indent=2, ensure_ascii=False))
        else:
            for f in found:
                self.stdout.write(self.style.MIGRATE_HEADING(f["page"]))
                for level, word in WORDS:
                    if level == "ok" and not options["all"]:
                        continue
                    style = {"mend": self.style.ERROR, "look": self.style.WARNING}.get(level, str)
                    for r in f["results"]:
                        if r["level"] == level:
                            self.stdout.write("  " + style(f"{word} {r['check']}: {r['found']}"))
        mend = sum(r["level"] == "mend" for f in found for r in f["results"])
        if mend:
            raise CommandError(f"{mend} to mend.", returncode=1)
        if unread:
            raise CommandError("Not every page could be read, which says nothing about it.", returncode=2)
        if not options["as_json"]:
            self.stdout.write(self.style.SUCCESS("Nothing to mend."))


class Here:
    """This project, served to nobody but this command, for as long as it looks. Static files come along."""

    def __init__(self, needed):
        self.needed, self.url, self.thread, self.errors = needed, "", None, []

    def went_wrong(self, sender, request=None, **kwargs):
        """With DEBUG off nobody would see why a page gives a 500."""
        kind, error = sys.exc_info()[:2]
        said = f"{request.path if request else ''}: {kind.__name__ if kind else 'error'}: {error}"
        if said not in self.errors:
            self.errors.append(said)

    def __enter__(self):
        if not self.needed:
            return self
        from django.conf import settings
        from django.contrib.staticfiles.handlers import StaticFilesHandler
        from django.db import connections
        from django.test.testcases import LiveServerThread
        from django.test.utils import override_settings

        # As the live site: no debug pages, no turn to https, which nobody answers here.
        self.settings = override_settings(
            DEBUG=False, SECURE_SSL_REDIRECT=False, PREPEND_WWW=False, ALLOWED_HOSTS=[*settings.ALLOWED_HOSTS, "localhost"],
        )
        self.settings.enable()
        got_request_exception.connect(self.went_wrong)
        shared = {c.alias: c for c in connections.all() if c.vendor == "sqlite" and c.is_in_memory_db()}
        for c in shared.values():
            c.inc_thread_sharing()
        self.shared = shared
        self.thread = LiveServerThread("localhost", static(StaticFilesHandler), connections_override=shared)
        self.thread.daemon = True
        self.thread.start()
        self.thread.is_ready.wait()
        if self.thread.error:
            self.__exit__()
            raise CommandError(f"The project could not be served here: {self.thread.error}")
        self.url = f"http://localhost:{self.thread.port}"
        return self

    def __exit__(self, *exc):
        if self.thread:
            got_request_exception.disconnect(self.went_wrong)
            self.thread.terminate()
            for c in self.shared.values():
                c.dec_thread_sharing()
            self.settings.disable()


def static(handler):
    """Django's handler serves static files only while DEBUG is on; here they come from the finders all the same."""
    from django.contrib.staticfiles.views import serve

    class Handler(handler):
        def get_base_url(self):
            from django.conf import settings
            return settings.STATIC_URL or "/static/"

        def serve(self, request):
            return serve(request, self.file_path(request.path), insecure=True)

    return Handler
