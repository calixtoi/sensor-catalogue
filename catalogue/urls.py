from django.urls import path
from . import views

app_name = 'catalogue'

urlpatterns = [
    path('', views.home, name='home'),
    path('search/', views.search, name='search'),
    path('category/<slug:slug>/', views.category_list, name='category'),
    path('component/<str:part_number>/', views.component_detail, name='component_detail'),
]
