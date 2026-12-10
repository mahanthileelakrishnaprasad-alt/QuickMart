from rest_framework import permissions
from rest_framework.authtoken.models import Token
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.response import Response
from rest_framework.views import APIView
from .serializers import RegisterSerializer, UserSerializer

class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]
    def post(self, request):
        s = RegisterSerializer(data=request.data); s.is_valid(raise_exception=True); user = s.save()
        return Response({"token": Token.objects.get_or_create(user=user)[0].key, "user": UserSerializer(user).data}, status=201)

class LoginView(ObtainAuthToken):
    def post(self, request, *a, **kw):
        s = self.serializer_class(data=request.data, context={"request": request}); s.is_valid(raise_exception=True)
        user = s.validated_data["user"]
        return Response({"token": Token.objects.get_or_create(user=user)[0].key, "user": UserSerializer(user).data})

class MeView(APIView):
    def get(self, request): return Response(UserSerializer(request.user).data)
