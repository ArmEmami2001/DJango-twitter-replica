from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'posts', views.PostViewSet, basename='post')
router.register(r'follows', views.FollowViewSet, basename='follow')
router.register(r'users', views.UserProfileViewSet, basename='user')

urlpatterns = [
    path('', include(router.urls)),
]

