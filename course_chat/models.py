"""
Database models for course_chat.
"""
from django.conf import settings
from django.db import models
from django.utils import timezone
from opaque_keys.edx.django.models import CourseKeyField


class ChatThread(models.Model):
    """
    One conversation per student per course, 
    between the student and the course instructor.
    """

    # which Open edX course this chat belongs to, 
    # without creating a database relationship with CourseOverview.
    course_key = CourseKeyField(max_length=255, db_index=True)
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='course_chat_threads',
    )
    created_at = models.DateTimeField(auto_now_add=True) # conversation originally started.
    last_message_at = models.DateTimeField(default=timezone.now, db_index=True) # conversation was last active.

    class Meta:
        unique_together = ('course_key', 'student')
        ordering = ['-last_message_at']

    def __str__(self):
        return f'{self.course_key} / {self.student_id}'


class ChatMessage(models.Model):
    """
    A single message inside a ChatThread, sent by the student or by an instructor.
    """

    thread = models.ForeignKey(
        ChatThread,
        on_delete=models.CASCADE,
        related_name='messages',
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='course_chat_messages',
    )
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True, db_index=True) # each individual message was sent.
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['created_at', 'id']

    @property #Allows a method to behave like an attribute.
    def from_student(self):
        """True when the student wrote this message, False when an instructor did."""
        return self.sender_id == self.thread.student_id

    def __str__(self):
        return f'Message {self.pk} in thread {self.thread_id}'

class ChatAttachment(models.Model):
    message = models.ForeignKey(ChatMessage,on_delete=models.CASCADE,related_name='attachments')
    file = models.FileField(upload_to='course_chat/attachments')
