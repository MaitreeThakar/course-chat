from django.urls import reverse
from opaque_keys.edx.keys import CourseKey
from xmodule.modulestore.django import modulestore
from common.djangoapps.student.models import CourseEnrollment
from common.djangoapps.student.roles import CourseInstructorRole
from openedx.core.lib.course_tabs import CourseTabPluginManager
from lms.djangoapps.courseware.tabs import get_course_tab_list

print('Registered tab types:', sorted(t.type for t in CourseTabPluginManager.get_tab_types() if t.type.startswith('course_')))

course = modulestore().get_course(CourseKey.from_string('course-v1:TrentUniversity+CS101+2027_W2'))
print('Course loaded:', course is not None)

instructors = list(CourseInstructorRole(course.id).users_with_role())
print('Instructors:', [u.username for u in instructors])
enrollment = CourseEnrollment.objects.filter(course_id=course.id, is_active=True).exclude(user__in=instructors).select_related('user').first()
learner = enrollment.user if enrollment else None
print('Learner used:', learner.username if learner else None)

for label, user in (('INSTRUCTOR', instructors[0] if instructors else None), ('LEARNER', learner)):
    if user is None:
        print(label, '-> no user found')
        continue
    tabs = get_course_tab_list(user, course)
    print(label, user.username, [t.name for t in tabs])
    for t in tabs:
        if t.type.startswith('course_'):
            print('   ', t.type, '->', t.link_func(course, reverse))
