"""Send Epson "Remote Mode" maintenance commands over the raw print port.

Epson inkjets accept a bi-directional control language called Remote Mode,
entered from ESC/P 2 with ``ESC ( R ... REMOTE1`` and left with
``ESC NUL NUL NUL``. Inside it, ``NC`` prints the nozzle-check pattern and
``CH`` runs a head cleaning. These are the same commands Epson's own printer
utilities send. Nothing is read back: the raw port is write-only for us.
"""
from __future__ import annotations

import asyncio
import logging

_LOGGER = logging.getLogger(__name__)

# Leave IEEE 1284.4 packet mode so the printer parses the stream as ESC/P 2.
EXIT_PACKET_MODE = b"\x00\x00\x00\x1b\x01@EJL 1284.4\n@EJL     \n"
INITIALIZE = b"\x1b@"
ENTER_REMOTE = b"\x1b(R\x08\x00\x00REMOTE1"
EXIT_REMOTE = b"\x1b\x00\x00\x00"

CMD_NOZZLE_CHECK = b"NC\x02\x00\x00\x00"
CMD_HEAD_CLEANING = b"CH\x02\x00\x00\x00"  # 00 = clean all colours
# Job end: tells the printer the job is finished so it ejects the page.
CMD_JOB_END = b"JE\x01\x00\x00"
# ESC/P form feed: eject the sheet the nozzle-check pattern was printed on.
FORM_FEED = b"\x0c"


class PrinterError(Exception):
    """The printer could not be reached or refused the job."""


def build_job(command: bytes, eject: bool = False) -> bytes:
    """Wrap one Remote Mode command in a complete job.

    ``eject`` adds a form feed for commands that print a page (nozzle check),
    so the sheet comes out. Head cleaning prints nothing and must not feed paper.
    """
    return (
        EXIT_PACKET_MODE
        + INITIALIZE
        + ENTER_REMOTE
        + command
        + EXIT_REMOTE
        + (FORM_FEED if eject else b"")
        + INITIALIZE
        + ENTER_REMOTE
        + CMD_JOB_END
        + EXIT_REMOTE
    )


async def async_send(host: str, port: int, payload: bytes, timeout: float = 10) -> None:
    """Open the raw port, send the payload and close cleanly."""
    try:
        reader, writer = await asyncio.wait_for(asyncio.open_connection(host, port), timeout)
    except (OSError, asyncio.TimeoutError) as err:
        raise PrinterError(f"Cannot connect to {host}:{port}: {err}") from err
    try:
        writer.write(payload)
        await asyncio.wait_for(writer.drain(), timeout)
        if writer.can_write_eof():
            writer.write_eof()
        # Give the printer a moment to take the job before we hang up.
        try:
            await asyncio.wait_for(reader.read(1024), 2)
        except asyncio.TimeoutError:
            pass
    except (OSError, asyncio.TimeoutError) as err:
        raise PrinterError(f"Sending to {host}:{port} failed: {err}") from err
    finally:
        writer.close()
        try:
            await writer.wait_closed()
        except OSError:
            pass
    _LOGGER.debug("Sent %d bytes to %s:%s", len(payload), host, port)


async def async_is_online(host: str, port: int, timeout: float = 4) -> bool:
    """Return True if the raw print port accepts a connection."""
    try:
        _, writer = await asyncio.wait_for(asyncio.open_connection(host, port), timeout)
    except (OSError, asyncio.TimeoutError):
        return False
    writer.close()
    try:
        await writer.wait_closed()
    except OSError:
        pass
    return True
