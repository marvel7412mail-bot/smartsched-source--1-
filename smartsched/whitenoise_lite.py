"""Tiny static file middleware so we can serve /static/ even when DEBUG=False
without pulling in the real whitenoise package."""
import mimetypes
from pathlib import Path
from django.conf import settings
from django.http import FileResponse, HttpResponseNotFound


class WhiteNoiseMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        self.prefix = settings.STATIC_URL.rstrip('/') + '/'
        self.roots = [Path(p) for p in (settings.STATICFILES_DIRS or [])]
        if getattr(settings, 'STATIC_ROOT', None):
            self.roots.append(Path(settings.STATIC_ROOT))

    def __call__(self, request):
        path = request.path
        if path.startswith(self.prefix):
            rel = path[len(self.prefix):]
            for root in self.roots:
                candidate = (root / rel).resolve()
                try:
                    if candidate.is_file() and str(candidate).startswith(str(root.resolve())):
                        ctype, _ = mimetypes.guess_type(str(candidate))
                        return FileResponse(open(candidate, 'rb'), content_type=ctype or 'application/octet-stream')
                except Exception:
                    continue
            return HttpResponseNotFound()
        return self.get_response(request)
