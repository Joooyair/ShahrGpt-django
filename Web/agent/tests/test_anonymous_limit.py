from django.contrib.sessions.backends.db import SessionStore
from django.test import SimpleTestCase

from agent.services.anonymous_limit import (
    anonymous_limit_exceeded,
    mark_anonymous_message_used,
)


class AnonymousLimitTests(SimpleTestCase):
    def setUp(self):
        self.session = SessionStore()

    def test_first_request_not_limited(self):
        self.assertFalse(anonymous_limit_exceeded(self.session))

    def test_second_request_limited_after_mark(self):
        mark_anonymous_message_used(self.session)
        self.assertTrue(anonymous_limit_exceeded(self.session))

    def test_mark_sets_session_modified(self):
        mark_anonymous_message_used(self.session)
        self.assertTrue(self.session.modified)
