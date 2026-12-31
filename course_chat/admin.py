"""
Django admin for course_chat.
"""
from django.contrib import admin

from course_chat.models import ChatMessage, ChatThread,ChatAttachment


class ChatMessageInline(admin.TabularInline):
    model = ChatMessage
    extra = 0
    raw_id_fields = ("sender",)
    readonly_fields = ("created_at", "read_at")


@admin.register(ChatThread)
class ChatThreadAdmin(admin.ModelAdmin):
    list_display = ("id", "course_key", "student", "created_at", "last_message_at")
    list_filter = ("course_key",)
    search_fields = ("student__username", "student__email", "course_key")
    raw_id_fields = ("student",)
    ordering = ("-last_message_at",)
    inlines = [ChatMessageInline]


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    list_display = ("id", "thread", "sender", "short_body", "created_at", "read_at")
    list_filter = ("created_at",)
    search_fields = ("body", "sender__username", "thread__student__username")
    raw_id_fields = ("thread", "sender")
    ordering = ("-created_at",)

    @admin.display(description="Message")
    def short_body(self, obj):
        return obj.body[:60]

admin.site.register(ChatAttachment)