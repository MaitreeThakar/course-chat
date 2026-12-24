"""
course_chat Django application initialization.
"""

from django.apps import AppConfig


class CourseChatConfig(AppConfig):
    """
    Configuration for the course_chat Django application.
    """

    name = 'course_chat'

    plugin_app = {
        "url_config": {
            "lms.djangoapp": {
                "namespace": "course_chat",
                "regex": r"^api/course_chat/",
                "relative_path": "urls",
            },
        },
    }
