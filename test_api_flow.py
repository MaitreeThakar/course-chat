from django.contrib.auth import get_user_model
from opaque_keys.edx.keys import CourseKey
from rest_framework.test import APIClient

from course_chat.models import ChatThread

COURSE = 'course-v1:TrentUniversity+CS101+2027_W2'
BASE = f'/api/course_chat/v1/courses/{COURSE}'
User = get_user_model()
admin = User.objects.get(username='admin')
monu = User.objects.get(username='monu')


def client(user):
    c = APIClient(HTTP_HOST='local.openedx.io')
    c.force_authenticate(user=user)
    return c


def show(label, resp):
    print('>>', label, '->', resp.status_code, resp.json() if resp.status_code != 204 else '')
    return resp


learner, instructor = client(monu), client(admin)

show('1  learner reads own thread (expect 200, empty)', learner.get(f'{BASE}/my-thread/messages/'))
show('2  learner sends empty message (expect 400)', learner.post(f'{BASE}/my-thread/messages/', {'body': '   '}, format='json'))
first = show('3  learner sends message (expect 201)', learner.post(f'{BASE}/my-thread/messages/', {'body': 'Hello sir, I have a question'}, format='json'))
threads = show('4  instructor lists threads (expect 1 thread, unread 1)', instructor.get(f'{BASE}/threads/'))
thread_id = threads.json()['threads'][0]['id']
show('5  instructor opens thread (expect 1 message from_student true)', instructor.get(f'{BASE}/threads/{thread_id}/messages/'))
show('6  instructor replies (expect 201)', instructor.post(f'{BASE}/threads/{thread_id}/messages/', {'body': 'Sure, ask away'}, format='json'))
show('7  learner reads all (expect 2 messages)', learner.get(f'{BASE}/my-thread/messages/'))
show('8  learner polls after first id (expect only the reply)', learner.get(f'{BASE}/my-thread/messages/?after={first.json()["id"]}'))
show('9  instructor lists threads again (expect unread 0)', instructor.get(f'{BASE}/threads/'))
show('10 learner tries instructor thread list (expect 403)', learner.get(f'{BASE}/threads/'))
show('11 learner tries instructor thread messages (expect 403)', learner.get(f'{BASE}/threads/{thread_id}/messages/'))
show('12 instructor tries learner endpoint (expect 403)', instructor.get(f'{BASE}/my-thread/messages/'))
show('13 unknown course (expect 404)', learner.get('/api/course_chat/v1/courses/course-v1:No+Such+Course/my-thread/messages/'))
show('14 too long message (expect 400)', learner.post(f'{BASE}/my-thread/messages/', {'body': 'x' * 2001}, format='json'))

ChatThread.objects.filter(course_key=CourseKey.from_string(COURSE), student=monu).delete()
print('>> cleanup done, threads left:', ChatThread.objects.filter(course_key=CourseKey.from_string(COURSE)).count())
