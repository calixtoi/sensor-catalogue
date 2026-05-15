from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register('categories', views.CategoryViewSet, basename='category')
router.register('components', views.ComponentViewSet, basename='component')

urlpatterns = [
    path('v1/', include(router.urls)),
]
