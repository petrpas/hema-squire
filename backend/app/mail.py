"""Outgoing email. The Mailer protocol is the swap point: OutboxMailer (dev)
serializes each message into an outbox directory and logs it; SmtpMailer
delivers for real, and get_mailer picks between them on configuration."""

import logging
import smtplib
import ssl
from datetime import UTC, datetime
from email.headerregistry import Address
from email.message import EmailMessage
from email.utils import parseaddr
from pathlib import Path
from typing import Protocol

from app.config import settings

logger = logging.getLogger(__name__)


class Mailer(Protocol):
    def send(self, message: EmailMessage) -> None: ...


class OutboxMailer:
    def __init__(self, directory: str | Path):
        self.directory = Path(directory)

    def send(self, message: EmailMessage) -> None:
        self.directory.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%f")
        path = self.directory / f"{stamp}.eml"
        path.write_bytes(bytes(message))
        logger.info("email to %s (%s) -> %s", message["To"], message["Subject"], path)


class SmtpMailer:
    """Delivery over STARTTLS. The app knows nothing about the provider beyond
    host, port and credentials, so any transactional endpoint fits."""

    def __init__(self, host: str, port: int = 587, user: str = "", password: str = ""):
        self.host = host
        self.port = port
        self.user = user
        self.password = password

    def send(self, message: EmailMessage) -> None:
        with smtplib.SMTP(self.host, self.port, timeout=30) as smtp:
            smtp.starttls(context=ssl.create_default_context())
            if self.user:
                smtp.login(self.user, self.password)
            smtp.send_message(message)
        logger.info("email to %s (%s) sent via %s", message["To"], message["Subject"], self.host)


class NoRecipientError(ValueError):
    """A message was built for nobody.

    Raised rather than skipped. A fencer record created on the tournament's
    behalf may hold no address (spec `fencer-accounts`), and nothing is supposed
    to write to one — but "nothing does" has to be a property of this door
    rather than of every caller happening to avoid it. That distinction is not
    academic: dormancy kept the scheduler away from issued registrations and did
    not keep the organizer away, and confirming a queue of payment proposals
    would have mailed a roster that registered a season ago.

    Not a silent skip, because every function in `emails.py` sends something a
    person is meant to receive. One that quietly sends nothing is the worse bug:
    the caller believes it worked, and the fencer reports months later that
    nothing arrived.
    """


def _named_sender(sender: str, name: str) -> Address:
    """Squire's own address under another name. The library quotes and encodes
    the name but refuses a line break outright, so any run of whitespace is
    made one space first."""
    return Address(" ".join(name.split()), addr_spec=parseaddr(sender)[1])


def build_message(
    to: str | None,
    sender: str,
    subject: str,
    body: str,
    qr: bytes | None = None,
    qr_eur: bytes | None = None,
    named_qrs: list[tuple[str, bytes]] | None = None,
    reply_to: str | None = None,
    sender_name: str | None = None,
) -> EmailMessage:
    if not to:
        raise NoRecipientError(f"no recipient for a message subject {subject!r}")
    message = EmailMessage()
    message["From"] = _named_sender(sender, sender_name) if sender_name else sender
    message["To"] = to
    message["Subject"] = subject
    if reply_to:
        message["Reply-To"] = reply_to
    # on every message, so that an out-of-office reply is not provoked (spec
    # outgoing-mail, Squire's messages are marked automatic)
    message["Auto-Submitted"] = "auto-generated"
    message.set_content(body)
    if qr is not None:
        message.add_attachment(qr, maintype="image", subtype="png", filename="platba-qr.png")
    # a tournament that also takes EUR sends two QRs; the filenames distinguish
    # them so a payer picks the currency deliberately
    if qr_eur is not None:
        message.add_attachment(
            qr_eur, maintype="image", subtype="png", filename="platba-qr-eur.png"
        )
    # codes named for what they pay — a deposit beside the total, each in both
    # currencies — so a payer picks one deliberately (spec registration)
    for filename, png in named_qrs or []:
        message.add_attachment(png, maintype="image", subtype="png", filename=filename)
    return message


_outbox = OutboxMailer(settings.email_outbox_dir)


def get_mailer() -> Mailer:
    """Configuration presence decides, not a mode flag: if an SMTP host is set,
    mail is real. Read per call so a test can set the host and see the switch."""
    if settings.smtp_host:
        return SmtpMailer(
            host=settings.smtp_host,
            port=settings.smtp_port,
            user=settings.smtp_user,
            password=settings.smtp_password,
        )
    return _outbox
