"""Sending e-mails through Resend (PO decisions sfv-16, sfv-23)."""

import pytest
import resend
from resend.exceptions import ResendError

from common import mail
from config import settings

# The `outbox` fixture replaces `_deliver` in every test; keep the real one.
real_deliver = mail._deliver


@pytest.fixture
def sent_batches(monkeypatch):
    """Batches passed to `resend.Batch.send`; nothing reaches Resend."""
    batches = []

    def fake_send(params, options=None):
        batches.append(params)
        return {"data": [{"id": str(i)} for i in range(len(params))]}

    monkeypatch.setattr(resend.Batch, "send", fake_send)
    monkeypatch.setattr(settings, "RESEND_API_KEY", "re_test")
    monkeypatch.setattr(settings, "MAIL_FROM", "Studio <no-reply@studio.pl>")
    return batches


def test_sends_batch_with_api_key(sent_batches):
    real_deliver([mail.Mail("jan@example.com", "Temat", "Treść")])

    assert resend.api_key == "re_test"
    assert sent_batches == [
        [
            {
                "from": "Studio <no-reply@studio.pl>",
                "to": ["jan@example.com"],
                "subject": "Temat",
                "text": "Treść",
            }
        ]
    ]


def test_splits_into_batches_of_100(sent_batches):
    real_deliver([mail.Mail(f"k{i}@example.com", "T", "B") for i in range(150)])

    assert [len(batch) for batch in sent_batches] == [100, 50]


def test_without_api_key_only_logs(monkeypatch, caplog):
    monkeypatch.setattr(settings, "RESEND_API_KEY", None)
    monkeypatch.setattr(
        resend.Batch, "send", lambda *a, **k: pytest.fail("must not call Resend")
    )

    real_deliver([mail.Mail("jan@example.com", "Temat", "Kod: 123456")])

    assert "Kod: 123456" in caplog.text


def test_send_never_raises(monkeypatch, sent_batches, caplog):
    def failing(params, options=None):
        raise ResendError(
            code=500,
            error_type="application_error",
            message="down",
            suggested_action="",
        )

    monkeypatch.setattr(mail, "_deliver", real_deliver)
    monkeypatch.setattr(resend.Batch, "send", failing)

    mail.send([mail.Mail("jan@example.com", "Temat", "Treść")])

    assert "Could not send 1 e-mail(s)" in caplog.text


def test_sends_html(sent_batches):
    real_deliver([mail.Mail("jan@example.com", "Temat", html="<p>Treść</p>")])

    [[params]] = sent_batches
    assert params["html"] == "<p>Treść</p>"
    assert "text" not in params


def test_sends_html_with_text_fallback(sent_batches):
    real_deliver(
        [mail.Mail("jan@example.com", "Temat", body="Treść", html="<p>Treść</p>")]
    )

    [[params]] = sent_batches
    assert (params["text"], params["html"]) == ("Treść", "<p>Treść</p>")


def test_mail_needs_body_or_html():
    with pytest.raises(ValueError, match="body or html"):
        mail.Mail("jan@example.com", "Temat")


def test_html_only_mail_is_logged_without_api_key(monkeypatch, caplog):
    monkeypatch.setattr(settings, "RESEND_API_KEY", None)

    real_deliver([mail.Mail("jan@example.com", "Temat", html="<p>Kod: 123456</p>")])

    assert "<p>Kod: 123456</p>" in caplog.text
