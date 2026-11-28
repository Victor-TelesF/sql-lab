"""Local immutable releases and checksummed input files."""

from dataclasses import dataclass
from datetime import UTC, datetime
import errno
import hashlib
from http.client import HTTPException
import json
import os
from pathlib import Path
import re
from shutil import copyfileobj
from tempfile import NamedTemporaryFile, TemporaryDirectory
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from lab import ROOT


USER_AGENT = "SQL-Lab/0.1 (local study; bounded historical acquisition)"


def dataset_root(source):
    return Path(os.environ.get("SQL_LAB_DATA_ROOT", ROOT / "data")).resolve() / source


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _request(url, *, user_agent=USER_AGENT):
    return urlopen(Request(url, headers={
        "User-Agent": user_agent,
        "Accept-Encoding": "identity",
    }), timeout=45)


def _retry(operation):
    for attempt in range(4):
        try:
            return operation()
        except (URLError, HTTPException, TimeoutError, ConnectionError) as exc:
            transient = not isinstance(exc, HTTPError) or exc.code in (408, 429, 500, 502, 503, 504)
            if attempt == 3 or not transient:
                raise
            retry_after = exc.headers.get("Retry-After", "") if isinstance(exc, HTTPError) else ""
            sleep(int(retry_after) if retry_after.isdecimal() else 2 ** attempt)


def response_text(url):
    def read():
        with _request(url) as response:
            return response.read().decode("utf-8")

    return _retry(read)


def download(directory, name, url, *, user_agent=USER_AGENT, **details):
    path = directory / name
    path.parent.mkdir(parents=True, exist_ok=True)

    def transfer():
        with _request(url, user_agent=user_agent) as response, path.open("wb") as stream:
            copyfileobj(response, stream, length=1024 ** 2)
            return dict(response.headers.items())

    headers = {key.lower(): value for key, value in _retry(transfer).items()}
    size = path.stat().st_size
    if not size or ("content-length" in headers and size != int(headers["content-length"])):
        raise ValueError(f"Transferência incompleta: {url}")
    return dict(name=name, url=url, bytes=size, sha256=sha256(path),
                last_modified=headers.get("last-modified"), etag=headers.get("etag"), **details)


def _identity(source, parameters, files):
    payload = [source, parameters, [dict(name=f["name"], url=f["url"], sha256=f["sha256"]) for f in files]]
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


@dataclass(frozen=True)
class Snapshot:
    directory: Path
    manifest: dict

    @property
    def id(self):
        return self.manifest["snapshot_id"]

    @property
    def files(self):
        return self.manifest["files"]

    @property
    def parameters(self):
        return self.manifest["parameters"]


def read_snapshot(source, snapshot_id, *, verify=False):
    if not re.fullmatch(r"[0-9a-f]{64}", snapshot_id):
        raise ValueError("Identificador de snapshot inválido.")
    directory = dataset_root(source) / "snapshots" / snapshot_id
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    files = manifest["files"]
    if manifest["source"] != source or manifest["snapshot_id"] != snapshot_id or snapshot_id != _identity(
        source, manifest["parameters"], files,
    ):
        raise ValueError(f"Identidade do snapshot divergente: {snapshot_id}")
    names = set()
    for file in files:
        name = Path(file["name"])
        if name.is_absolute() or ".." in name.parts or name in names:
            raise ValueError(f"Caminho inválido ou duplicado no manifesto: {name}")
        names.add(name)
        path = directory / name
        if verify and (path.stat().st_size != file["bytes"] or sha256(path) != file["sha256"]):
            raise ValueError(f"Arquivo divergente do manifesto: {name}")
    return Snapshot(directory, manifest)


def acquire(source, parameters, collect):
    releases = dataset_root(source) / "snapshots"
    releases.mkdir(parents=True, exist_ok=True)
    extracted = datetime.now(UTC).isoformat(timespec="seconds")
    with TemporaryDirectory(prefix=".acquiring-", dir=releases) as temporary:
        directory = Path(temporary)
        files = sorted(collect(directory), key=lambda f: f["name"])
        if not files:
            raise ValueError("A fonte não devolveu arquivos.")
        snapshot_id = _identity(source, parameters, files)
        manifest = dict(source=source, snapshot_id=snapshot_id, extracted_at=extracted,
                        parameters=parameters, files=files)
        (directory / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        try:
            directory.rename(releases / snapshot_id)
        except OSError as exc:
            if exc.errno not in (errno.EEXIST, errno.ENOTEMPTY):
                raise
            read_snapshot(source, snapshot_id, verify=True)
    return snapshot_id


def current_snapshot(source, *, verify=False):
    pointer = dataset_root(source) / "current"
    return read_snapshot(source, pointer.read_text(encoding="ascii").strip(), verify=verify)


def publish_pointer(snapshot):
    pointer = dataset_root(snapshot.manifest["source"]) / "current"
    if pointer.is_file() and pointer.read_text(encoding="ascii").strip() == snapshot.id:
        return
    with NamedTemporaryFile("w", encoding="ascii", dir=pointer.parent, prefix=".current-", delete=False) as file:
        temporary = Path(file.name)
        file.write(snapshot.id + "\n")
    try:
        os.replace(temporary, pointer)
    finally:
        temporary.unlink(missing_ok=True)
