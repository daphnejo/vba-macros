"""Project-level helper views."""
import posixpath

from django.conf import settings
from django.http import Http404
from django.views.static import serve


def serve_public_media(request, path):
    """
    Development-only media server that refuses private upload directories.

    The path is normalised *before* the prefix check so that tricks such as
    ``foo/../yechimlar/file.pdf`` cannot bypass the restriction.
    """
    normalized = posixpath.normpath(path).lstrip("/")
    if any(normalized.startswith(prefix) or normalized == prefix.rstrip("/")
           for prefix in settings.PRIVATE_MEDIA_PREFIXES):
        raise Http404
    return serve(request, normalized, document_root=settings.MEDIA_ROOT)
