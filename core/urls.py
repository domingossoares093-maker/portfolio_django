from django.urls import path
from . import views

app_name = 'core'
urlpatterns = [
    path('', views.index, name='index'),
    path('projetu/', views.project_list, name='projects'),
    path('projetu/<slug:slug>/', views.project_detail, name='project_detail'),
    path('cv/', views.cv_public, name='cv'),
    path('cv/pdf/', views.cv_public_pdf, name='cv_pdf'),
]
