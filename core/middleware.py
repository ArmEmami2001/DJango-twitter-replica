from urllib.parse import parse_qs

from channels.auth import AuthMiddlewareStack
from channels.db import database_sync_to_async
from django.contrib.auth.models import AnonymousUser
from django.utils.deprecation import MiddlewareMixin
from rest_framework_simplejwt.authentication import JWTAuthentication


class JWTAuthMiddleware:
    """
    Allow WebSocket connections to authenticate using a JWT access token.

    The token can be supplied via query string (?token=...) or with an
    Authorization header (Authorization: Bearer <token>).
    """

    def __init__(self, inner):
        self.inner = inner
        self.jwt_auth = JWTAuthentication()

    @staticmethod
    def _get_token_from_headers(scope):
        headers = dict(scope.get("headers", []))
        auth_header = headers.get(b"authorization")
        if not auth_header:
            return None
        try:
            prefix, token = auth_header.decode().split(" ")
        except ValueError:
            return None
        if prefix.lower() != "bearer":
            return None
        return token

    @staticmethod
    def _get_token_from_query(scope):
        query_string = scope.get("query_string", b"").decode()
        query_params = parse_qs(query_string)
        tokens = query_params.get("token") or query_params.get("access")
        if not tokens:
            return None
        return tokens[0]

    async def __call__(self, scope, receive, send):
        scope["user"] = AnonymousUser()

        token = self._get_token_from_headers(scope) or self._get_token_from_query(scope)
        if token:
            user = await self._authenticate(token)
            if user:
                scope["user"] = user

        return await self.inner(scope, receive, send)

    async def _authenticate(self, token):
        try:
            validated_token = self.jwt_auth.get_validated_token(token)
            return await database_sync_to_async(self.jwt_auth.get_user)(validated_token)
        except Exception:
            return None


def JWTAuthMiddlewareStack(inner):
    """
    Stack JWT auth on top of the default session based AuthMiddlewareStack.
    """

    return JWTAuthMiddleware(AuthMiddlewareStack(inner))


class CSRFExemptAPIMiddleware(MiddlewareMixin):
    """
    Exempt all /api/ routes from CSRF protection since we use JWT authentication.
    """

    def process_request(self, request):
        if request.path.startswith('/api/'):
            setattr(request, '_dont_enforce_csrf_checks', True)
            # Debug logging
            import logging
            logger = logging.getLogger(__name__)
            logger.debug(f"CSRF exemption applied for {request.path}")
        return None

