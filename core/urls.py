from django.urls import path

from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('upload/', views.upload, name='upload'),
    path('results/', views.results, name='results'),
    path('results/<int:pk>/edit/', views.submission_edit, name='submission_edit'),
    path('results/<int:pk>/delete/', views.submission_delete, name='submission_delete'),
    path('result/<int:pk>/', views.result, name='result'),
    path('result/<int:pk>/subject/', views.set_subject, name='set_subject'),
    path('guides/', views.exam_list, name='exams'),
    path('guides/new/', views.exam_create, name='exam_create'),
    path('guides/<int:exam_id>/edit/', views.exam_edit, name='exam_edit'),
    path('guides/<int:exam_id>/delete/', views.exam_delete, name='exam_delete'),
]