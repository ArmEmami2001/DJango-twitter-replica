from django.contrib import admin
from .models import ChatRoom, Message


@admin.register(ChatRoom)
class ChatRoomAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'is_group', 'created_at', 'updated_at']
    list_filter = ['is_group', 'created_at']
    search_fields = ['name']
    filter_horizontal = ['participants']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ['id', 'room', 'sender', 'content', 'is_read', 'created_at']
    list_filter = ['is_read', 'created_at', 'room']
    search_fields = ['content', 'sender__username']
    readonly_fields = ['created_at', 'read_at']
    date_hierarchy = 'created_at'
