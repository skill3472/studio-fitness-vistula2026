import logging
from dataclasses import dataclass

import resend

from config import settings

logger = logging.getLogger(__name__)

RESEND_BATCH_LIMIT = 100  # most messages Resend accepts in one batch request


@dataclass(frozen=True)
class Mail:
    """
    One e-mail. Give a plain-text `body`, an `html` version, or both: with both,
    clients that cannot show HTML fall back to the text.

    Raises:
        ValueError: When neither `body` nor `html` is given
    """

    to: str
    subject: str
    body: str | None = None
    html: str | None = None

    def __post_init__(self) -> None:
        if not self.body and not self.html:
            raise ValueError("An e-mail needs a body or html")


def _deliver(mails: list[Mail]) -> None:
    """
    Sends the messages with the Resend SDK, or only logs them when
    RESEND_API_KEY is not set.

    Raises:
        resend.exceptions.ResendError: When Resend refuses a batch
    """
    if not settings.RESEND_API_KEY:
        for mail in mails:
            logger.warning(
                "RESEND_API_KEY not set, e-mail not sent. To: %s, subject: %s\n%s",
                mail.to,
                mail.subject,
                mail.body or mail.html,
            )
        return

    resend.api_key = settings.RESEND_API_KEY
    for start in range(0, len(mails), RESEND_BATCH_LIMIT):
        batch = [_params(mail) for mail in mails[start : start + RESEND_BATCH_LIMIT]]
        resend.Batch.send(batch)


def _params(mail: Mail) -> resend.Emails.SendParams:
    """The Resend payload of one e-mail; only the versions it has are sent."""
    params: resend.Emails.SendParams = {
        "from": settings.MAIL_FROM,
        "to": [mail.to],
        "subject": mail.subject,
    }
    if mail.body:
        params["text"] = mail.body
    if mail.html:
        params["html"] = mail.html
    return params


def send(mails: list[Mail]) -> None:
    """
    Sends e-mails without ever raising: a mail failure must not undo the action
    that triggered the message (it is already committed). Meant to run as a
    background task, after the response.
    """
    if not mails:
        return
    try:
        _deliver(mails)
    except Exception:
        logger.exception("Could not send %d e-mail(s)", len(mails))
