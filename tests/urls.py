from django.contrib.sites.models import Site
from django.http import HttpResponse
from django.urls import path

TEXT = " ".join(["Invoices for plumbers, sent from the van before the coffee is cold."] * 12)
GOOD = f"""<!doctype html><html lang="en"><head><title>Pipework: invoices for plumbers</title>
<meta name="viewport" content="width=device-width"><meta name="description" content="Invoices for plumbers, sent from the van.">
</head><body><h1>Pipework</h1><p>{TEXT}</p><a href="/pricing/">Pricing</a> <a href="/privacy/">Privacy</a>
<a href="/terms/">Terms</a> <a href="mailto:me@pipework.test">Mail</a></body></html>"""


def page(html):
    return lambda request: HttpResponse(html)


def rows(request):
    return HttpResponse(GOOD.replace("<h1>Pipework</h1>", f"<h1>{Site.objects.count()} sites</h1>"))


def fails(request):
    raise ValueError("no plumber")


urlpatterns = [
    path("fails/", fails),
    path("", page(GOOD)),
    path("pricing/", page(GOOD)), path("privacy/", page(GOOD)), path("terms/", page(GOOD)),
    path("rows/", rows),
    path("hidden/", page(GOOD.replace("<head>", '<head><meta name="robots" content="noindex">'))),
    path("broken/", page(GOOD.replace("/pricing/", "/nowhere/"))),
]
