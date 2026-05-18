from django.urls import path
from . import views

app_name = 'catalogue'

urlpatterns = [
    path('', views.home, name='home'),
    path('search/', views.search, name='search'),
    path('category/<slug:slug>/', views.category_list, name='category'),
    path('component/<str:part_number>/', views.component_detail, name='component_detail'),
    path('component/<str:part_number>/upload-image/', views.upload_image, name='upload_image'),
    path('component/<str:part_number>/edit/', views.component_edit, name='component_edit'),
    path('register/', views.register, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
]
