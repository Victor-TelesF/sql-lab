"""NHTSA recall campaigns since 2010 with their texts and recalled products, from the NHTSA flat file."""

from collections import defaultdict
from datetime import date
from pathlib import Path
import re
from shutil import copyfile
from urllib.parse import urlencode
from zipfile import ZipFile

from . import postgres, snapshots


SOURCE = "nhtsa"
# Fields of the DOT export, kept in the snapshot as the independent reference for 2024.
DOT_COLUMNS = (
    "nhtsa_id", "report_received_date", "recall_type", "manufacturer",
    "potentially_affected", "component", "mfr_campaign_number",
)
QUERY = {
    "$where": "report_received_date >= '2024-01-01T00:00:00' AND report_received_date < '2025-01-01T00:00:00'",
    "$select": ",".join(DOT_COLUMNS),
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
ARCHIVE_MEMBER = "FLAT_RCL_POST_2010.txt"
PARAMETERS = dict(
    edition="2026-11-29", geography="United States", received_from="2010-01-01", received_to="2026-11-20",
    source_file="FLAT_RCL_POST_2010.zip", grain="one row per NHTSA campaign and one row per recalled product record",
    attribution="National Highway Traffic Safety Administration, Office of Defects Investigation, "
                "U.S. Department of Transportation, Recalls Data",
    license="https://www.usa.gov/government-works",
)
CAMPAIGN_COUNT, PRODUCT_COUNT = 15_435, 248_698
TYPES = {"V": "Vehicle", "E": "Equipment", "T": "Tire", "C": "Child Seat"}
FLAGS = {"Yes": True, "No": False}
CAMPAIGN_COLUMNS = (
    "campaign_id", "received_on", "recall_type", "manufacturer", "potential_units", "component",
    "defect_summary", "consequence_summary", "corrective_action", "notes", "do_not_drive", "park_outside",
    "initiated_by", "manufacturer_campaign_number", "owners_notified_on", "record_created_on",
    "regulation_part", "safety_standard",
)
PRODUCT_COLUMNS = (
    "record_id", "campaign_id", "make", "model", "model_year", "component", "product_manufacturer",
    "production_began_on", "production_ended_on", "part_name", "part_description", "part_number",
)
STRUCTURE = """
-- The first edition had only the 2024 campaigns, without texts. Replace it in the same transaction.
DO $$ BEGIN
    IF to_regclass('nhtsa.campaigns') IS NOT NULL AND NOT EXISTS (
        SELECT FROM information_schema.columns
        WHERE table_schema = 'nhtsa' AND table_name = 'campaigns' AND column_name = 'defect_summary'
    ) THEN
        DROP TABLE nhtsa.campaigns;
    END IF;
END $$;
CREATE TABLE IF NOT EXISTS nhtsa.campaigns (
    campaign_id text PRIMARY KEY CHECK (campaign_id <> ''),
    received_on date NOT NULL CHECK (received_on >= '2010-01-01'),
    recall_type text NOT NULL CHECK (recall_type IN ('Child Seat', 'Equipment', 'Tire', 'Vehicle')),
    manufacturer text NOT NULL CHECK (manufacturer <> ''),
    potential_units integer NOT NULL CHECK (potential_units >= 0),
    component text NOT NULL CHECK (component <> ''),
    defect_summary text NOT NULL CHECK (defect_summary <> ''),
    consequence_summary text NOT NULL CHECK (consequence_summary <> ''),
    corrective_action text NOT NULL CHECK (corrective_action <> ''),
    notes text CHECK (notes <> ''),
    do_not_drive boolean NOT NULL,
    park_outside boolean NOT NULL,
    initiated_by text CHECK (initiated_by IN ('MFR', 'ODI', 'OVSC')),
    manufacturer_campaign_number text CHECK (manufacturer_campaign_number <> ''),
    owners_notified_on date,
    record_created_on date NOT NULL,
    regulation_part text CHECK (regulation_part <> ''),
    safety_standard text CHECK (safety_standard <> '')
);
CREATE TABLE IF NOT EXISTS nhtsa.products (
    record_id integer PRIMARY KEY,
    campaign_id text NOT NULL REFERENCES nhtsa.campaigns,
    make text NOT NULL CHECK (make <> ''),
    model text NOT NULL CHECK (model <> ''),
    model_year smallint CHECK (model_year BETWEEN 1900 AND 2100),
    component text NOT NULL CHECK (component <> ''),
    product_manufacturer text NOT NULL CHECK (product_manufacturer <> ''),
    production_began_on date,
    production_ended_on date,
    part_name text CHECK (part_name <> ''),
    part_description text CHECK (part_description <> ''),
    part_number text CHECK (part_number <> '')
);
CREATE INDEX IF NOT EXISTS products_campaign_id_idx ON nhtsa.products (campaign_id);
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


def _date(text):
    """Return the published date, implausible years included, or None when the field is empty."""
    return date(int(text[:4]), int(text[4:6]), int(text[6:])) if text else None


def _main_category(components):
    """Return the category the DOT portal displays: the first one alphabetically, ignoring punctuation."""
    return min({component.partition(":")[0].strip() for component in components},
               key=lambda category: re.sub(r"[^A-Z0-9]", "", category.upper()))


def _read(snapshot):
    if snapshot.parameters != PARAMETERS or {entry["name"] for entry in snapshot.files} != FILES.keys():
        raise ValueError("Inventário ou parâmetros divergentes da NHTSA.")
    for entry in snapshot.files:
        _check_file(entry)

    campaigns, components, products = {}, defaultdict(set), []
    with ZipFile(snapshot.directory / "FLAT_RCL_POST_2010.zip") as archive, archive.open(ARCHIVE_MEMBER) as stream:
        for line in stream:
            (record, campaign, make, model, year, number, component, manufacturer, began, ended, kind, units,
             notified, initiator, maker, received, created, part, standard, defect, consequence, remedy, notes,
             _, part_name, part_description, part_number, do_not_drive, park_outside) = (
                field.strip() for field in line.decode("utf-8").rstrip("\r\n").split("\t"))
            details = (_date(received), TYPES[kind], manufacturer, int(units), defect, consequence, remedy,
                       notes or None, FLAGS[do_not_drive], FLAGS[park_outside], initiator or None, number or None,
                       _date(notified), _date(created), part or None, standard or None)
            if campaigns.setdefault(campaign, details) != details:
                raise ValueError(f"Dados divergentes dentro da campanha {campaign}.")
            components[campaign].add(component)
            # The layout defines model year 9999 as unknown or not applicable.
            products.append((int(record), campaign, make, model, None if year == "9999" else int(year), component,
                             maker, _date(began), _date(ended), part_name or None, part_description or None,
                             part_number or None))
    if (len(campaigns), len(products)) != (CAMPAIGN_COUNT, PRODUCT_COUNT):
        raise ValueError("Campanhas ou produtos da NHTSA incompletos.")

    rows = [(campaign, *details[:4], _main_category(components[campaign]), *details[4:])
            for campaign, details in campaigns.items()]
    return ({"campaigns": (CAMPAIGN_COLUMNS, rows), "products": (PRODUCT_COLUMNS, products)},
            dict(campaign_rows=len(rows), product_rows=len(products)))


def prepare(snapshot_id):
    snapshot = snapshots.read_snapshot(SOURCE, snapshot_id, verify=True)
    tables, statistics = _read(snapshot)
    return postgres.publish_tables(SOURCE, STRUCTURE, tables, snapshot, statistics)


def validate():
    publication = postgres.published(SOURCE)
    snapshot = snapshots.read_snapshot(SOURCE, publication["snapshot_id"], verify=True)
    tables, statistics = _read(snapshot)
    if publication != dict(snapshot.manifest, statistics=statistics):
        raise ValueError("O manifesto da NHTSA publicado diverge do snapshot local.")
    postgres.verify_tables(SOURCE, tables)
    return dict(snapshot_id=snapshot.id, **statistics)
