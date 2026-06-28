from local_rag.api.schemas.chat import ChatTokenEventPayload
from local_rag.api.sse import format_sse


def test_sse_event_contract__token_sse_event_format__uses_compact_json() -> None:
    assert format_sse(
        "token",
        ChatTokenEventPayload(message_id="m1", token="Hi", conversation_id="c1"),
    ) == (
        'event: token\ndata: {"messageId":"m1","token":"Hi","conversationId":"c1"}\n\n'
    )


def test_sse_event_contract__citation_sse_event_format__uses_compact_json() -> None:
    payload = {
        "messageId": "m1",
        "sourceFilename": "notes.txt",
        "snippet": "alpha",
        "sourcePath": "/docs/notes.txt",
        "chunkId": "chunk-1",
        "ordinal": 2,
    }

    assert format_sse("citation", payload) == (
        'event: citation\ndata: {"messageId":"m1","sourceFilename":"notes.txt",'
        '"snippet":"alpha","sourcePath":"/docs/notes.txt","chunkId":"chunk-1",'
        '"ordinal":2}\n\n'
    )


def test_sse_event_contract__error_sse_event_format__uses_compact_json() -> None:
    payload = {
        "code": "llm_stream_lost",
        "message": "Local model stream was interrupted.",
        "recoverable": True,
        "hint": None,
    }

    assert format_sse("error", payload) == (
        'event: error\ndata: {"code":"llm_stream_lost",'
        '"message":"Local model stream was interrupted.","recoverable":true,"hint":null}\n\n'
    )


def test_sse_event_contract__question_too_large__is_valid_chat_error_event_payload() -> (
    None
):
    from local_rag.api.schemas.chat import ChatErrorEventPayload

    payload = ChatErrorEventPayload(
        code="question_too_large",
        message="Question alone exceeds input budget.",
        recoverable=False,
    )

    rendered = format_sse("error", payload)
    assert '"code":"question_too_large"' in rendered
    assert '"recoverable":false' in rendered


def test_sse_event_contract__warning_sse_event_format__uses_compact_json() -> None:
    from local_rag.api.schemas.chat import ChatWarningEventPayload

    payload = ChatWarningEventPayload(
        code="saving_unavailable",
        message="Saving is unavailable for this session.",
    )

    rendered = format_sse("warning", payload)
    assert rendered == (
        'event: warning\ndata: {"code":"saving_unavailable",'
        '"message":"Saving is unavailable for this session."}\n\n'
    )


def test_sse_event_contract__done_sse_event_format__uses_compact_json() -> None:
    assert format_sse("done", {"messageId": "m1", "status": "complete"}) == (
        'event: done\ndata: {"messageId":"m1","status":"complete"}\n\n'
    )
