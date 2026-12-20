from conftest import envelope, invoke, skill


def test_request_response_summary_omits_tokens_and_person_data(fake_ha, caplog):
    fake_ha.state["text"] = "Private question content"
    event = envelope()
    event["context"]["System"]["user"]["accessToken"] = "private-linked-token"
    event["context"]["System"]["person"] = {"personId": "private-person-id"}
    event["context"]["System"]["device"]["supportedInterfaces"] = {"AudioPlayer": {}, "Alexa.Presentation.APL": {}}
    skill.lambda_handler(event, None)
    logs = caplog.text
    assert "request type=LaunchRequest" in logs and "response id=test-request" in logs
    assert "AudioPlayer" in logs and "Alexa.Presentation.APL" in logs
    for private in [
        "private-linked-token",
        "private-person-id",
        "test-device",
        "Private question content",
        "test-only-token",
    ]:
        assert private not in logs


def test_http_error_summary_has_status_without_response_payload(fake_ha, caplog):
    fake_ha.get_status = 401
    fake_ha.raw_state = "private-response-body"
    invoke()
    assert "status=401" in caplog.text
    assert "ha_state=HaStateError" in caplog.text
    assert "private-response-body" not in caplog.text


def test_screen_launch_and_delayed_end_callback(fake_ha, caplog):
    fake_ha.state["request_id"] = "first"
    launch = envelope()
    launch["context"]["System"]["device"]["supportedInterfaces"] = {"Alexa.Presentation.APL": {}}
    first = skill.lambda_handler(launch, None)
    assert first["response"]["shouldEndSession"] is False
    assert "card" not in first["response"]
    assert not first["response"].get("directives")

    # A second launch alone must not resolve the previous unanswered question.
    fake_ha.state.update(event="test_b", request_id="second")
    second = invoke()
    assert not fake_ha.events

    invoke(kind="SessionEndedRequest", reason="EXCEEDED_MAX_REPROMPTS", attributes=first["sessionAttributes"])
    assert "SessionEndedRequest reason=EXCEEDED_MAX_REPROMPTS" in caplog.text
    invoke(kind="IntentRequest", intent="AMAZON.YesIntent", attributes=second["sessionAttributes"])
    assert [(e["event_id"], e["request_id"], e["event_response_type"]) for e in fake_ha.events] == [
        ("test_a", "first", "ResponseNone"),
        ("test_b", "second", "ResponseYes"),
    ]


def test_session_error_logs_reason_without_error_details(fake_ha, caplog):
    event = envelope(kind="SessionEndedRequest", reason="ERROR", attributes=invoke()["sessionAttributes"])
    event["request"]["error"] = {"type": "INVALID_RESPONSE", "message": "private-detail"}
    skill.lambda_handler(event, None)
    assert "SessionEndedRequest reason=ERROR" in caplog.text
    assert "private-detail" not in caplog.text
    assert not fake_ha.events
