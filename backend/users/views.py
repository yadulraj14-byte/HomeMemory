from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.tokens import RefreshToken
from .serializers import RegisterSerializer, ProfileSerializer


class RegisterView(generics.CreateAPIView):

    serializer_class = RegisterSerializer
    authentication_classes = []
    permission_classes = [AllowAny]


class LogoutView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):
        raw_refresh = request.data.get('refresh') if isinstance(request.data, dict) else None
        if not isinstance(raw_refresh, str) or not raw_refresh.strip():
            return Response(
                {'detail': 'Refresh token is required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            token = RefreshToken(raw_refresh.strip())
        except TokenError:
            return Response(
                {'detail': 'Invalid or expired refresh token.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        token_user_id = token.get(api_settings.USER_ID_CLAIM)
        if token_user_id is None or str(token_user_id) != str(request.user.pk):
            return Response(
                {'detail': 'You cannot log out a token that belongs to another user.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        token.blacklist()
        return Response(
            {'message': 'Logged out successfully.'},
            status=status.HTTP_200_OK,
        )




class ProfileView(generics.RetrieveUpdateAPIView):

    serializer_class = ProfileSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'patch', 'head', 'options']

    def get_object(self):
        return self.request.user

    def get(self, request, *args, **kwargs):
        serializer = self.get_serializer(self.get_object())
        return Response({
            "message": "Welcome to HomeMemory!",
            **serializer.data,
        })

    def patch(self, request, *args, **kwargs):
        user = self.get_object()
        serializer = self.get_serializer(user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({
            "message": "Profile updated successfully.",
            **serializer.data,
        })
