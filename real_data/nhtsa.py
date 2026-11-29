"""NHTSA recall campaigns received in 2024, as published by the DOT."""

import csv
from datetime import date
from pathlib import Path
from shutil import copyfile
from urllib.parse import urlencode

from . import postgres, snapshots


SOURCE = "nhtsa"
SOURCE_COLUMNS = (
    "nhtsa_id", "report_received_date", "recall_type", "manufacturer",
    "potentially_affected", "component", "mfr_campaign_number",
)
QUERY = {
    "$where": "report_received_date >= '2024-01-01T00:00:00' AND report_received_date < '2025-01-01T00:00:00'",
    "$select": ",".join(SOURCE_COLUMNS),
    "$order": "nhtsa_id,component",
    "$limit": 3000,
}
ZIP_ROOT = "https://static.nhtsa.gov/odi/ffdd/rcl/"
FILES = {
    "dot-2024.csv": (
        "https://data.transportation.gov/resource/6axg-epim.csv?" + urlencode(QUERY),
        "413006ea4a9abcb1c9bd8b81e621f1d27c51b0d58b5e3442519ede4e7da37983",
    ),
    "dot-metadata.json": (
        "https://data.transportation.gov/api/views/6axg-epim.json",
        "672ed3f33dd91fdb1bf29bda22739da352c2401b1c83c04de74660368c8235f0",
    ),
    "FLAT_RCL_POST_2010.zip": (
        ZIP_ROOT + "FLAT_RCL_POST_2010.zip",
        "a615e6ac54c7230d5ba0e56332bb899125108d3cc99ebe09357e706475f02b9a",
    ),
    "RCL.txt": (
        ZIP_ROOT + "RCL.txt",
        "3438cc7e4131efa401dfe6437dbe035607e092c129155dfb411d459d58802203",
    ),
}
PARAMETERS = dict(
    edition="2026-11-29", geography="United States", received_year=2024,
    source_table="6axg-epim", grain="one row per NHTSA campaign",
    attribution="National Highway Traffic Safety Administration, Office of Defects Investigation, "
                "U.S. Department of Transportation, Recalls Data",
    license="https://www.usa.gov/government-works",
)
COLUMNS = ("campaign_id", "received_on", "recall_type", "manufacturer", "potential_units", "component")
STRUCTURE = """
CREATE TABLE IF NOT EXISTS nhtsa.campaigns (
    campaign_id text PRIMARY KEY CHECK (campaign_id ~ '^[0-9]{2}[CETV][0-9]{6}$'),
    received_on date NOT NULL CHECK (received_on >= '2024-01-01' AND received_on < '2025-01-01'),
    recall_type text NOT NULL CHECK (recall_type IN ('Child Seat', 'Equipment', 'Tire', 'Vehicle')),
    manufacturer text NOT NULL CHECK (btrim(manufacturer) <> ''),
    potential_units integer NOT NULL CHECK (potential_units >= 0),
    component text NOT NULL CHECK (btrim(component) <> '')
);
"""


def configure(parser):
    parser.add_argument("--from-directory", type=Path, required=True,
                        help="Pasta com os quatro arquivos da edição de 29/11/2026.")


def _check_file(entry):
    if (entry["url"], entry["sha256"]) != FILES[entry["name"]]:
        raise ValueError(f"Arquivo fora da edição avaliada da NHTSA: {entry['name']}.")


def acquire(args):
    def collect(directory):
        for name, (url, _) in FILES.items():
            target = directory / name
            copyfile(args.from_directory / name, target)
            entry = dict(name=name, url=url, bytes=target.stat().st_size, sha256=snapshots.sha256(target))
            _check_file(entry)
            yield entry

    return snapshots.acquire(SOURCE, PARAMETERS, collect)


def _read(snapshot):
    if snapshot.parameters != PARAMETERS or {entry["name"] for entry in snapshot.files} != FILES.keys():
        raise ValueError("Inventário ou parâmetros divergentes da NHTSA.")
    for entry in snapshot.files:
        _check_file(entry)

    rows = []
    with (snapshot.directory / "dot-2024.csv").open(encoding="utf-8", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        if tuple(next(reader, ())) != SOURCE_COLUMNS:
            raise ValueError("Cabeçalho da exportação do DOT incompatível.")
        for campaign, timestamp, kind, manufacturer, units, component, _ in reader:
            day, _, time = timestamp.partition("T")
            if time != "00:00:00.000":
                raise ValueError(f"Data incompatível na campanha {campaign}.")
            rows.append((campaign, date.fromisoformat(day), kind, manufacturer, int(units), component))
    if len(rows) != 1073 or len({row[0] for row in rows}) != len(rows):
        raise ValueError("Campanhas da NHTSA incompletas ou repetidas.")
    return rows, dict(campaign_rows=len(rows))


def prepare(snapshot_id):
    snapshot = snapshots.read_snapshot(SOURCE, snapshot_id, verify=True)
    rows, statistics = _read(snapshot)
    return postgres.publish(SOURCE, "campaigns", STRUCTURE, COLUMNS, rows, snapshot, statistics)


def validate():
    publication = postgres.published(SOURCE)
    snapshot = snapshots.read_snapshot(SOURCE, publication["snapshot_id"], verify=True)
    rows, statistics = _read(snapshot)
    if publication != dict(snapshot.manifest, statistics=statistics):
        raise ValueError("O manifesto da NHTSA publicado diverge do snapshot local.")
    postgres.verify_rows(SOURCE, "campaigns", COLUMNS, rows)
    return dict(snapshot_id=snapshot.id, **statistics)
