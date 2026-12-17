from deepgram.core.http_sse._decoders import SSEDecoder


def test_blank_line_after_only_id_does_not_dispatch_event():
    decoder = SSEDecoder()

    assert decoder.decode("id: 42") is None
    assert decoder.decode("") is None


def test_blank_line_after_only_retry_does_not_dispatch_event():
    decoder = SSEDecoder()

    assert decoder.decode("retry: 1000") is None
    assert decoder.decode("") is None


def test_blank_line_after_only_event_name_does_not_dispatch_event():
    decoder = SSEDecoder()

    assert decoder.decode("event: ping") is None
    assert decoder.decode("") is None


def test_spurious_fields_do_not_leak_into_next_real_event():
    decoder = SSEDecoder()

    decoder.decode("event: ping")
    assert decoder.decode("") is None
    decoder.decode("id: 42")
    assert decoder.decode("") is None
    decoder.decode("data: hello")

    event = decoder.decode("")
    assert event is not None
    assert event.data == "hello"
    assert event.event == "message"
    assert event.id == "42"


def test_event_with_data_is_still_dispatched():
    decoder = SSEDecoder()

    assert decoder.decode("event: update") is None
    assert decoder.decode("data: first") is None
    assert decoder.decode("data: second") is None

    event = decoder.decode("")
    assert event is not None
    assert event.event == "update"
    assert event.data == "first\nsecond"
