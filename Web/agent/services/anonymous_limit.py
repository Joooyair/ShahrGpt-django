"""One free agent turn per browser session for unauthenticated /agent/response/ users."""

from asgiref.sync import sync_to_async

SESSION_KEY = "agent_anonymous_message_used"


def anonymous_limit_exceeded(session) -> bool:
    return bool(session.get(SESSION_KEY))


def mark_anonymous_message_used(session) -> None:
    session[SESSION_KEY] = True
    session.modified = True


async def async_anonymous_limit_exceeded(request) -> bool:
    return await sync_to_async(anonymous_limit_exceeded)(request.session)


async def async_mark_anonymous_message_used(request) -> None:
    await sync_to_async(mark_anonymous_message_used)(request.session)
