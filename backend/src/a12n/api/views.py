from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework_simplejwt import views as jwt

from a12n.api.serializers import TokenObtainPairResponseSerializer
from a12n.api.throttling import AuthAnonRateThrottle


@extend_schema(responses={200: TokenObtainPairResponseSerializer})
class TokenObtainPairView(jwt.TokenObtainPairView):
    throttle_classes = [AuthAnonRateThrottle]


class TokenRefreshView(jwt.TokenRefreshView):
    throttle_classes = [AuthAnonRateThrottle]


@extend_schema(responses={200: OpenApiTypes.OBJECT})
class TokenBlacklistView(jwt.TokenBlacklistView):
    pass
