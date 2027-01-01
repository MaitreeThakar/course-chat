"""
API views for course_chat.
"""
from django.db import transaction
from django.db.models import Count, F, OuterRef, Q, Subquery
from django.utils import timezone
from edx_rest_framework_extensions.auth.jwt.authentication import JwtAuthentication
from opaque_keys import InvalidKeyError
from opaque_keys.edx.keys import CourseKey
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from common.djangoapps.student.models import CourseEnrollment
from common.djangoapps.student.roles import CourseInstructorRole
from openedx.core.djangoapps.content.course_overviews.models import CourseOverview

from course_chat.models import ChatMessage, ChatThread, ChatAttachment
from course_chat.uploads import validate_image,validate_document,ALLOWED_DOCUMENT_TYPES,ALLOWED_IMAGE_TYPES

MAX_BODY_LENGTH = 2000
PAGE_SIZE = 200


def _parse_course_key(course_id):
    """Return the CourseKey for an existing course, or None."""
    try:
        course_key = CourseKey.from_string(course_id)
    except InvalidKeyError:
        return None
    if not CourseOverview.objects.filter(id=course_key).exists(): #check atleast 1 match
        return None
    return course_key


def _serialize_message(message, viewer):
    """
    This function converts a ChatMessage model instance into a dictionary 
    that can be returned as JSON.
    """
    return {
        'id': message.id,
        'body': message.body,
        'attachments':[
            {
                'filename':attachment.file.name,
                'url':attachment.file.url,
            }
            for attachment in message.attachments.all()
        ],
        'created_at': message.created_at.isoformat(),
        'from_student': message.sender_id == message.thread.student_id,
        'sender': message.sender.username,
        'is_mine': message.sender_id == viewer.id,
    }


def _list_messages(thread, request, incoming_from_student):
    """
    Return the thread's messages and mark the other side's messages as read.

    Without ?after= the latest PAGE_SIZE messages are returned; with ?after=<id>
    only the messages newer than that id are returned.
    """
    # thread.messages gives access to messages.
    queryset = thread.messages.select_related('thread', 'sender')

    after = request.query_params.get('after') # accesses query parameters from the URL.
    if after:
        try:
            after_id = int(after)
        except ValueError:
            return Response({'error': 'invalid-after'}, status=400)

        # Retrieve up to 200 messages newer than the ID provided by the frontend, ordered from oldest to newest.
        messages = list(queryset.filter(id__gt=after_id).order_by('created_at', 'id')[:PAGE_SIZE])
    else:
        # Retrieves the latest 200 messages, newest first.
        messages = list(queryset.order_by('-created_at', '-id')[:PAGE_SIZE])
        messages.reverse() # oldest to newest

    unread_ids = [
        message.id for message in messages
        if message.read_at is None
        and (message.sender_id == thread.student_id) == incoming_from_student # on instructor page (TRUE)
        #Asks: Was this message sent by the student? == Asks: Are we looking for messages sent by the student?
    ]
    if unread_ids:
        ChatMessage.objects.filter(id__in=unread_ids).update(read_at=timezone.now())

    return Response({'messages': [_serialize_message(message, request.user) for message in messages]})


def _create_message(thread, request):
    """Validate the request body and store a new message from the caller."""
    body = request.data.get('body')
    uploaded_files = request.FILES.getlist('files')

    if len(uploaded_files) > 5:
        return Response(
            {'error': 'too-many-files', 'max_files': 5},
            status=400
        )

    for uploaded_file in uploaded_files:
        if uploaded_file.content_type in ALLOWED_IMAGE_TYPES:
            validate_image(uploaded_file)
        elif uploaded_file.content_type in ALLOWED_DOCUMENT_TYPES:
            validate_document(uploaded_file)
        else:
            return Response(
                {'error': 'unsupported-file-type'},
                status=400
            )
            
    if isinstance(body, str):  
        body = body.strip()
    else:
        body = ''

    if not body and not uploaded_files:
        return Response({'error': 'empty-message'}, status=400)

    if len(body) > MAX_BODY_LENGTH:
        return Response({'error': 'message-too-long', 'max_length': MAX_BODY_LENGTH}, status=400)

    with transaction.atomic():
        message = ChatMessage.objects.create(thread=thread, sender=request.user, body=body)
        for uploaded_file in uploaded_files:
            ChatAttachment.objects.create(message = message,file=uploaded_file)
        ChatThread.objects.filter(pk=thread.pk).update(last_message_at=message.created_at)
    return Response(_serialize_message(message, request.user), status=201)


class ChatBaseView(APIView):
    """Shared authentication settings for all course_chat endpoints."""

    authentication_classes = (JwtAuthentication, SessionAuthentication)
    permission_classes = (IsAuthenticated,)


class LearnerMessagesView(ChatBaseView):
    """
    GET: messages of the logged-in learner's own thread.
    POST: send a message to the instructor.
    """

    def _check(self, request, course_id):
        course_key = _parse_course_key(course_id)
        if course_key is None:
            return None, Response({'error': 'course-not-found'}, status=404)
        if CourseInstructorRole(course_key).has_user(request.user):
            return None, Response({'error': 'forbidden'}, status=403)
        if not CourseEnrollment.is_enrolled(request.user, course_key):
            return None, Response({'error': 'forbidden'}, status=403)
        return course_key, None

    def get(self, request, course_id):
        course_key, error = self._check(request, course_id)
        if error:
            return error
        thread = ChatThread.objects.filter(course_key=course_key, student=request.user).first()
        if thread is None:
            return Response({'messages': []})
        return _list_messages(thread, request, incoming_from_student=False)

    def post(self, request, course_id):
        course_key, error = self._check(request, course_id)
        if error:
            return error
        thread, _ = ChatThread.objects.get_or_create(course_key=course_key, student=request.user)
        return _create_message(thread, request)


class InstructorBaseView(ChatBaseView):
    """Base for endpoints that only the course instructor may use."""

    def _check(self, request, course_id):
        course_key = _parse_course_key(course_id)
        if course_key is None:
            return None, Response({'error': 'course-not-found'}, status=404)
        if not CourseInstructorRole(course_key).has_user(request.user):
            return None, Response({'error': 'forbidden'}, status=403)
        return course_key, None


class ThreadListView(InstructorBaseView):
    """
    GET: students who have messaged, newest conversation first,
    with a last-message preview and an unread count.
    """

    def get(self, request, course_id):
        course_key, error = self._check(request, course_id)
        if error:
            return error
        # Prepare a query to find the latest message for each thread.
        # OuterRef('pk') refers to the ID of the ChatThread being processed.        
        last_message = ChatMessage.objects.filter(thread=OuterRef('pk')).order_by('-created_at', '-id')
        threads = (
            # Get all conversations belonging to this course.
            ChatThread.objects.filter(course_key=course_key)

             # Fetch student details along with each conversation.
            .select_related('student')

            # Add calculated information to each conversation.
            .annotate( # to add extra things with query
                unread_count=Count(
                    'messages',
                    filter=Q(messages__read_at__isnull=True, messages__sender_id=F('student_id')),
                ),
                last_message=Subquery(last_message.values('body')[:1]),
            )
            .order_by('-last_message_at')
        )
        return Response({
            'threads': [
                {
                    'id': thread.id,
                    'student_username': thread.student.username,
                    'last_message': thread.last_message,
                    'last_message_at': thread.last_message_at.isoformat(),
                    'unread_count': thread.unread_count,
                }
                for thread in threads
            ]
        })


class ThreadMessagesView(InstructorBaseView):
    """
    GET: messages of one student's thread.
    POST: reply to that student.
    """

    def _get_thread(self, course_key, thread_id):
        # If a matching conversation exists, return the first matching object. otherwise None
        return ChatThread.objects.filter(pk=thread_id, course_key=course_key).first()

    def get(self, request, course_id, thread_id):
        course_key, error = self._check(request, course_id)
        if error:
            return error
        thread = self._get_thread(course_key, thread_id)
        if thread is None:
            return Response({'error': 'thread-not-found'}, status=404)
        return _list_messages(thread, request, incoming_from_student=True)

    def post(self, request, course_id, thread_id):
        course_key, error = self._check(request, course_id)
        if error:
            return error
        thread = self._get_thread(course_key, thread_id)
        if thread is None:
            return Response({'error': 'thread-not-found'}, status=404)
        return _create_message(thread, request)
