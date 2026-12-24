"""
Course tabs for course_chat: "Chat" for the course instructor and "Ask" for enrolled learners.
Both pages are rendered inside the Learning MFE.
"""
from django.conf import settings
from django.utils.translation import gettext_noop

from common.djangoapps.student.models import CourseEnrollment
from common.djangoapps.student.roles import CourseInstructorRole
from xmodule.tabs import CourseTab

DEFAULT_LEARNING_MFE_URL = 'http://apps.local.openedx.io:2000/learning'


def _learning_mfe_link(page):
    """
    Build a link function that points to a course page inside the Learning MFE.
    """
    def _link(course, reverse_func):  
        base_url = getattr(settings, 'LEARNING_MICROFRONTEND_URL', None) or DEFAULT_LEARNING_MFE_URL
        return f'{base_url}/course/{course.id}/{page}'
    return _link


def _is_instructor(user, course):
    return bool(
        user
        and user.is_authenticated
        and CourseInstructorRole(course.id).has_user(user)
    )


class InstructorChatTab(CourseTab):
    """
    "Chat" tab, visible only to the course instructor.
    """

    type = 'course_chat' # also the identifier registered in plugin's entry points.
    title = gettext_noop('Chat')
    priority = 300
    is_dynamic = True # depends on current user
    is_default = False
    allow_multiple = False

    @classmethod # can call it using the class without first creating an InstructorChatTab object.
    def is_enabled(cls, course, user=None):
        return _is_instructor(user, course)

    @property # makes a method accessible like an attribute.
    def link_func(self):
        return _learning_mfe_link('chat')


class LearnerAskTab(CourseTab):
    """
    "Ask" tab, visible to every enrolled learner (not to the instructor).
    """

    type = 'course_ask'
    title = gettext_noop('Ask')
    priority = 300
    is_dynamic = True
    is_default = False
    allow_multiple = False

    @classmethod
    def is_enabled(cls, course, user=None):
        if not user or not user.is_authenticated: # Is the user logged in?
            return False
        if _is_instructor(user, course):
            return False
        return bool(CourseEnrollment.is_enrolled(user, course.id)) # Is the user enrolled in this course?

    @property
    def link_func(self):
        return _learning_mfe_link('ask')
