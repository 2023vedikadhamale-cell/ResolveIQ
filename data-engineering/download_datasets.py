"""Download the five published data assets and preserve their original bytes."""
import hashlib
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen
from zipfile import BadZipFile, ZipFile

DATA = Path(__file__).resolve().parents[1] / "data"
UCI_URL = ("https://archive.ics.uci.edu/static/public/498/"
           "incident%2Bmanagement%2Bprocess%2Benriched%2Bevent%2Blog.zip")
UCI_SHA256 = "6294e29a311647306bfdfc85783f7df66517c197b9cd49aa5ee36ba9c525d1d6"
INCIDENT_CSV = "incident_event_log.csv"
ZENODO_FILES = "https://zenodo.org/records/7648117/files/"
TICKET_MD5 = {
    "X_train.csv": "0a79f0c2f95fcdb407f24b2c0ad7f7d1",
    "X_test.csv": "02328c4e09a78a41acb22ce17e6e0312",
    "y_train.csv": "90876921486a26a67bc1976da87305d9",
    "y_test.csv": "2f054c0e3d8cbbbd76adf30d13a7710a",
}


def checksum(path, algorithm):
    with path.open("rb") as source:
        return hashlib.file_digest(source, algorithm).hexdigest()


def preserve(path, content):
    """Publish complete bytes once. A simultaneous run cannot replace raw files."""
    with NamedTemporaryFile(dir=path.parent, delete=False) as stage:
        temporary = Path(stage.name)
    try:
        temporary.write_bytes(content)
        try:
            os.link(temporary, path)
        except FileExistsError:
            if path.read_bytes() != content:
                raise ValueError(f"Existing file differs, preserved {path}")
    finally:
        temporary.unlink()


def download(url, path, algorithm, expected):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if checksum(path, algorithm) != expected:
            raise ValueError(f"Existing file failed {algorithm} check, preserved {path}")
        return
    with urlopen(url, timeout=60) as response:
        content = response.read()
    if hashlib.new(algorithm, content).hexdigest() != expected:
        raise ValueError(f"Download failed {algorithm} check for {url}")
    preserve(path, content)


def extract_incidents(archive):
    with ZipFile(archive) as source:
        # Read only the named CSV. ZipFile verifies the member's CRC on read.
        preserve(archive.parent / INCIDENT_CSV, source.read(INCIDENT_CSV))


def main():
    archive = DATA / "raw/incidents" / "incident_event_log.zip"
    download(UCI_URL, archive, "sha256", UCI_SHA256)
    extract_incidents(archive)
    print(f"Verified {archive.name} and {INCIDENT_CSV}")
    for name, digest in TICKET_MD5.items():
        path = DATA / "raw/support_tickets" / name
        download(f"{ZENODO_FILES}{name}?download=1", path, "md5", digest)
        print(f"Verified {name}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, BadZipFile) as error:
        raise SystemExit(f"Ingestion stopped: {error}") from error
