# sanka_app/urls.py
from django.urls import path, re_path
from django.conf import settings
from sanka_app import views

urlpatterns = [
    # ============================================================
    # AUTHENTICATION
    # ============================================================
    path('api/register/', views.register, name='register'),
    path('api/login/', views.login_view, name='login'),
    path('api/logout/', views.logout_view, name='logout'),
    path('api/me/', views.current_user, name='current_user'),
    
    # ============================================================
    # PROFIL
    # ============================================================
    path('api/profile/<int:user_id>/', views.get_profile, name='get_profile'),
    path('api/profile/update/', views.update_profile, name='update_profile'),
    path('api/top-contributors/', views.get_top_contributors, name='top_contributors'),
    
    # ============================================================
    # KNOWLEDGE NODES
    # ============================================================
    path('api/nodes/', views.list_nodes, name='list_nodes'),
    path('api/nodes/<str:node_id>/', views.get_node, name='get_node'),
    path('api/nodes/reset/', views.reset_nodes, name='reset_nodes'),
    path('api/nodes/link/', views.link_nodes, name='link_nodes'),
    path('api/nodes/collect/', views.collect_node, name='collect_node'),
    path('api/nodes/<str:node_id>/like/', views.like_node, name='like_node'),
    
    # ============================================================
    # ASSISTANT VOCAL
    # ============================================================
    path('api/vocal-assistant/', views.vocal_assistant, name='vocal_assistant'),
    path('api/generate-report/', views.generate_report, name='generate_report'),
    path('api/recommend/', views.recommend, name='recommend'),
    
    # ============================================================
    # CONVERSATIONS
    # ============================================================
    path('api/conversations/', views.list_conversations, name='list_conversations'),
    path('api/conversations/<int:conversation_id>/', views.get_conversation, name='get_conversation'),
    path('api/conversations/<int:conversation_id>/delete/', views.delete_conversation, name='delete_conversation'),
    
    # ============================================================
    # DOCUMENTS
    # ============================================================
    path('api/documents/', views.list_documents, name='list_documents'),
    path('api/documents/upload/', views.upload_document, name='upload_document'),
    path('api/documents/<str:document_id>/', views.get_document, name='get_document'),
    path('api/documents/<str:document_id>/delete/', views.delete_document, name='delete_document'),
    path('api/documents/<str:document_id>/version/', views.document_version, name='document_version'),
    path('api/documents/<str:document_id>/annotate/', views.document_annotation, name='document_annotation'),
    path('api/documents/<str:document_id>/process/', views.process_document, name='process_document'),
    
    # ============================================================
    # MEDIA
    # ============================================================
    path('api/media/', views.list_media, name='list_media'),
    path('api/media/upload/', views.upload_media, name='upload_media'),
    
    # ============================================================
    # NOTIFICATIONS
    # ============================================================
    path('api/notifications/', views.list_notifications, name='list_notifications'),
    path('api/notifications/<int:notification_id>/read/', views.mark_notification_read, name='mark_notification_read'),
    path('api/notifications/read-all/', views.mark_all_notifications_read, name='mark_all_notifications_read'),
    
    # ============================================================
    # ACTIVITIES
    # ============================================================
    path('api/activities/', views.list_activities, name='list_activities'),
    
    # ============================================================
    # SOURCE CODE
    # ============================================================
    path('api/python/source/', views.python_source, name='python_source'),
]

# ============================================================
# DEV PROXY (Vite) / SPA FALLBACK
# ============================================================
if settings.DEBUG:
    # En développement, toutes les autres URLs vont vers le proxy Vite
    urlpatterns += [
        re_path(r'^(?P<path>.*)$', views.dev_proxy, name='dev_proxy'),
    ]
else:
    # En production, toutes les autres URLs vont vers le SPA build
    urlpatterns += [
        re_path(r'^(?P<path>.*)$', views.spa_fallback, name='spa_fallback'),
    ]