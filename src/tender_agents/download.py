"""Downloads the monthly files of the public tenders, one at a time.

The server cuts long downloads and cannot resume them (E-002). A file is downloaded whole, up to
three times, checked, and only then given its name. An original is never written over.
"""

import hashlib
import time
import zipfile
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

import httpx

SITE = "https://contrataciondelsectorpublico.gob.es/sindicacion"
DATASETS = {
    "state": f"{SITE}/sindicacion_643/licitacionesPerfilesContratanteCompleto3_{{month}}.zip",
    "regions": f"{SITE}/sindicacion_1044/PlataformasAgregadasSinMenores_{{month}}.zip",
}
TRIES = 3


class DownloadError(Exception):
    """The file could not be downloaded whole."""


def is_whole(file: Path) -> bool:
    try:
        with zipfile.ZipFile(file) as z:
            return z.testzip() is None
    except (zipfile.BadZipFile, EOFError):
        return False


def download_month(
    address: str,
    month: str,
    folder: Path,
    *,
    now: datetime | None = None,
    wait: Callable[[float], None] = time.sleep,
) -> Path:
    """The original of a month, downloaded only if it is not in the folder yet."""
    today = now or datetime.now(UTC)
    if month >= today.strftime("%Y%m"):
        raise DownloadError(f"{month} is not over: its file still changes")
    file = folder / f"{month}.zip"
    if file.exists():
        return file
    folder.mkdir(parents=True, exist_ok=True)
    part = folder / f"{month}.zip.part"
    reason = ""
    for attempt in range(TRIES):
        if attempt:
            wait(15 * attempt)
        try:
            with httpx.stream("GET", address.format(month=month), timeout=60) as answer:
                answer.raise_for_status()
                with part.open("wb") as out:
                    for block in answer.iter_bytes(1 << 20):
                        out.write(block)
        except httpx.HTTPError as error:
            reason = f"{type(error).__name__}: {error}"
            continue
        if is_whole(part):
            digest = hashlib.sha256()
            with part.open("rb") as f:
                while block := f.read(1 << 20):
                    digest.update(block)
            with (folder / "SHA256.txt").open("a") as log:
                when = datetime.now(UTC).isoformat(timespec="seconds")
                log.write(f"{digest.hexdigest()} {when} {month}.zip\n")
            part.rename(file)
            return file
        reason = "what arrived is not a complete ZIP"
    part.unlink(missing_ok=True)
    raise DownloadError(f"{month} failed {TRIES} times. {reason}")
