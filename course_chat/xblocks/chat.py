"""
Chat component for course units. It uses the same REST API as the Chat and Ask tabs.
"""
from html import escape

from web_fragments.fragment import Fragment
from xblock.core import XBlock
from xblock.fields import Scope, String
from xblock.utils.resources import ResourceLoader
from xblock.utils.studio_editable import StudioEditableXBlockMixin

loader = ResourceLoader(__name__)


class ChatXBlock(StudioEditableXBlockMixin, XBlock):
    """A Chat component that can be added to a course unit."""

    display_name = String(
        display_name="Display Name",
        default="Chat",
        scope=Scope.settings,
    )

    # Gives a working Edit form in Studio
    editable_fields = ("display_name",)
    # Tells Studio to use author_view for the preview
    has_author_view = True

    def student_view(self, context=None):
        course_id = str(self.scope_ids.usage_id.context_key)
        fragment = Fragment(f"""
            <div class="cc-chat" data-course-id="{escape(course_id)}">
              <h3>{escape(self.display_name)}</h3>
              <div class="cc-status">Loading...</div>
              <div class="cc-body" hidden>
                <ul class="cc-threads" hidden></ul>
                <div class="cc-conversation">
                  <div class="cc-messages"></div>
                  <form class="cc-form">
                    <textarea class="cc-input" rows="2" maxlength="2000"
                              placeholder="Type a message" aria-label="Message"></textarea>
                    <input
                        type="file"
                        class="cc-file"
                        accept="image/gif"
                        aria-label="Attach GIF"
                    >
                    <div class="cc-preview"></div>


    <div class="cc-preview"></div>

                    <button type="submit" class="cc-send">Send</button>
                  </form>
                </div>
              </div>
            </div>
        """)
        fragment.add_css(loader.load_unicode("static/chat.css"))
        fragment.add_javascript(loader.load_unicode("static/chat.js"))
        fragment.initialize_js("ChatXBlock")
        return fragment

    def author_view(self, context=None):
        return Fragment(
            f"<div><h3>{escape(self.display_name)}</h3>"
            "<p>The chat appears in the LMS. Use View Live to try it.</p></div>"
        )