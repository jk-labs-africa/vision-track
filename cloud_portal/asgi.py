"""
ASGI config pour VisionTrack Cloud Portal
"""
import os

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'cloud_portal.settings')

application = get_asgi_application()
