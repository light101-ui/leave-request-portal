from django.urls import path

from . import views

urlpatterns = [
    path('', views.leave_history, name='leave_history'),
    path('apply/', views.apply_leave, name='apply_leave'),
    path('queue/', views.approval_queue, name='approval_queue'),
    path('queue/<int:pk>/review/', views.review_request, name='review_request'),
]
