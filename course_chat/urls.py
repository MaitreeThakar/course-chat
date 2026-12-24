"""
URLs for course_chat.
"""
from django.urls import re_path

from openedx.core.constants import COURSE_ID_PATTERN

from course_chat import views

app_name = 'course_chat' # if reverse used then we can distinguish between app

urlpatterns = [
    re_path(
        rf'^v1/courses/{COURSE_ID_PATTERN}/my-thread/messages/$',
        views.LearnerMessagesView.as_view(),
        name='learner-messages',
    ),
    re_path(
        rf'^v1/courses/{COURSE_ID_PATTERN}/threads/$',
        views.ThreadListView.as_view(),
        name='thread-list',
    ),
    re_path(
        rf'^v1/courses/{COURSE_ID_PATTERN}/threads/(?P<thread_id>\d+)/messages/$',
        views.ThreadMessagesView.as_view(),
        name='thread-messages',
    ),
]
