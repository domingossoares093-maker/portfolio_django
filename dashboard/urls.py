from django.urls import path
from . import views

app_name = 'dashboard'
urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('', views.home, name='home'),
    path('profile/', views.profile_view, name='profile'),
    path('password/', views.password_view, name='password'),

    path('projects/', views.projects, name='projects'),
    path('projects/add/', views.project_form, name='project_add'),
    path('projects/<int:pk>/edit/', views.project_form, name='project_edit'),
    path('projects/<int:pk>/delete/', views.project_delete, name='project_delete'),
    path('projects/image/<int:pk>/delete/', views.project_image_delete, name='project_image_delete'),
    path('projects/file/<int:pk>/delete/', views.project_file_delete, name='project_file_delete'),
    path('projects/file/<int:pk>/toggle/', views.project_file_toggle, name='project_file_toggle'),

    path('skills/', views.skills, name='skills'),
    path('skills/add/', views.skills, {'action': 'add'}, name='skill_add'),
    path('skills/<int:pk>/edit/', views.skills, {'action': 'edit'}, name='skill_edit'),
    path('education/', views.education, name='education'),
    path('education/add/', views.education, {'action': 'add'}, name='education_add'),
    path('education/<int:pk>/edit/', views.education, {'action': 'edit'}, name='education_edit'),
    path('experience/', views.experience, name='experience'),
    path('experience/add/', views.experience, {'action': 'add'}, name='experience_add'),
    path('experience/<int:pk>/edit/', views.experience, {'action': 'edit'}, name='experience_edit'),
    path('family/', views.family, name='family'),
    path('family/add/', views.family, {'action': 'add'}, name='family_add'),
    path('family/<int:pk>/edit/', views.family, {'action': 'edit'}, name='family_edit'),
    path('gallery/', views.gallery, name='gallery'),
    path('gallery/add/', views.gallery, {'action': 'add'}, name='gallery_add'),
    path('gallery/<int:pk>/edit/', views.gallery, {'action': 'edit'}, name='gallery_edit'),

    path('messages/', views.messages_view, name='messages'),
    path('messages/<int:pk>/', views.messages_view, name='message_view'),

    path('delete/<str:kind>/<int:pk>/', views.delete_item, name='delete'),

    path('cv/', views.cv_builder, name='cv'),
    path('cv/preview/', views.cv_preview, name='cv_preview'),
    path('cv/pdf/', views.cv_pdf, name='cv_pdf'),
    path('cv/identidade/', views.cv_identity, name='cv_identity'),
    path('cv/template/', views.cv_templates, name='cv_templates'),
    path('cv/kor/', views.cv_colors, name='cv_colors'),
    path('cv/letra/', views.cv_typography, name='cv_typography'),
    path('cv/asinatura/', views.cv_signature, name='cv_signature'),
    path('matadalan/', views.guide, name='guide'),
]
