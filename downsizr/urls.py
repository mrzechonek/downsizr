"""
URL configuration for downsizr project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from terminations import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.home, name='home'),
    path('upload/', views.upload_agreement, name='upload_agreement'),
    path('agreement/<int:pk>/', views.agreement_detail, name='agreement_detail'),
    path('agreement/<int:pk>/create-agent/', views.create_agent, name='create_agent'),
    path('agreement/<int:pk>/contact/', views.contact_employee_view, name='contact_employee'),
    path('agreement/<int:pk>/terminate/', views.execute_termination_view, name='execute_termination'),
    path('agreement/<int:pk>/delete/', views.delete_agreement, name='delete_agreement'),
    path('chat/<str:chat_token>/', views.employee_chat, name='employee_chat'),
    path('chat/<str:chat_token>/message/', views.chat_message, name='chat_message'),
]

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
