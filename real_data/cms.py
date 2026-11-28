"""Install the CMS Open Payments General Payments release for Vermont in 2024."""

import errno
import json
from pathlib import Path
from sys import version_info
from tempfile import TemporaryDirectory
from urllib.parse import urlencode

from . import snapshots


SOURCE = "cms"
SITE = "https://openpaymentsdata.cms.gov"
DATASET = "e6b17c6a-2534-4207-a4a1-6746a14911ff"
DICTIONARY = "71ec19df-f5ef-5b99-b43b-e566e22670b7"
API = f"{SITE}/api/1/datastore/query/{DATASET}/0"
METASTORE = f"{SITE}/api/1/metastore/schemas"
LICENSE = "https://www.usa.gov/government-works"
PARAMETERS = dict(dataset=DATASET, program_year=2024, recipient_state="VT",
                  publication_date="2026-06-30", category="General Payments")
ROWS = 2570
PAGE_SIZE = 500
CSV = "general-payments.csv"
CSV_SHA256 = "fa9f1fc0d0920d39898351754c95d38124f27da5b6ef690fef938c3246afc0c9"
PARQUET = "general-payments.parquet"
USER_AGENT = f"Python-urllib/{version_info.major}.{version_info.minor} SQL-Lab/0.1 (educational data analysis)"

# Output name, official CSV header, DuckDB type.
FIELDS = (
    ("record_id", "Record_ID", "VARCHAR"),
    ("program_year", "Program_Year", "SMALLINT"),
    ("recipient_state", "Recipient_State", "VARCHAR"),
    ("payment_date", "Date_of_Payment", "DATE"),
    ("publication_date", "Payment_Publication_Date", "DATE"),
    ("change_type", "Change_Type", "VARCHAR"),
    ("dispute_status", "Dispute_Status_for_Publication", "VARCHAR"),
    ("delay_in_publication", "Delay_in_Publication_Indicator", "VARCHAR"),
    ("recipient_type", "Covered_Recipient_Type", "VARCHAR"),
    ("recipient_profile_id", "Covered_Recipient_Profile_ID", "VARCHAR"),
    ("recipient_primary_type", "Covered_Recipient_Primary_Type_1", "VARCHAR"),
    ("teaching_hospital_id", "Teaching_Hospital_ID", "VARCHAR"),
    ("payer_id", "Applicable_Manufacturer_or_Applicable_GPO_Making_Payment_ID", "VARCHAR"),
    ("payer_name", "Applicable_Manufacturer_or_Applicable_GPO_Making_Payment_Name", "VARCHAR"),
    ("amount_usd", "Total_Amount_of_Payment_USDollars", "DECIMAL(15,2)"),
    ("payment_count", "Number_of_Payments_Included_in_Total_Amount", "INTEGER"),
    ("payment_nature", "Nature_of_Payment_or_Transfer_of_Value", "VARCHAR"),
    ("payment_form", "Form_of_Payment_or_Transfer_of_Value", "VARCHAR"),
    ("related_product", "Related_Product_Indicator", "VARCHAR"),
)


def _requests():
    properties = {f"properties[{index}]": original.lower()
                  for index, (_, original, _) in enumerate(FIELDS)}
    query = {
        "conditions[0][property]": "recipient_state",
        "conditions[0][value]": PARAMETERS["recipient_state"],
        "conditions[0][operator]": "=",
        "sort[0][property]": "record_id",
        "sort[0][order]": "asc",
        **properties,
    }
    return {
        "dataset.json": f"{METASTORE}/dataset/items/{DATASET}",
        "dictionary.json": f"{METASTORE}/data-dictionary/items/{DICTIONARY}",
        CSV: f"{API}/download?" + urlencode(dict(query, format="csv")),
        **{
            f"page-{offset:04}.json": f"{API}?" + urlencode(
                dict(query, limit=PAGE_SIZE, offset=offset, schema="false"),
            )
            for offset in range(0, ROWS, PAGE_SIZE)
        },
    }


def configure(parser):
    parser.description = "General Payments de Vermont em 2024, publicação de 30/06/2026."


def _check_csv(file):
    if file["sha256"] != CSV_SHA256:
        raise ValueError("O CSV do CMS diverge da publicação de Vermont validada no piloto.")


def acquire(args):
    def collect(directory):
        for name, url in _requests().items():
            file = snapshots.download(directory, name, url, user_agent=USER_AGENT)
            if name == CSV:
                _check_csv(file)
            yield file

    return snapshots.acquire(SOURCE, PARAMETERS, collect)


def _check_source(snapshot):
    requests = _requests()
    files = {file["name"]: file for file in snapshot.files}
    if snapshot.parameters != PARAMETERS or {name: file["url"] for name, file in files.items()} != requests:
        raise ValueError("Parâmetros ou procedência do CMS divergentes.")
    _check_csv(files[CSV])

    metadata = json.loads((snapshot.directory / "dataset.json").read_bytes())
    dictionary = json.loads((snapshot.directory / "dictionary.json").read_bytes())
    documented = {field["name"].lower() for field in dictionary["data"]["fields"]}
    if (metadata["identifier"] != DATASET or metadata["modified"] != PARAMETERS["publication_date"]
            or metadata["accessLevel"] != "public" or metadata["license"] != LICENSE
            or metadata["distribution"][0]["describedBy"] != requests["dictionary.json"]
            or dictionary["identifier"] != DICTIONARY
            or not {name.lower() for _, name, _ in FIELDS} <= documented):
        raise ValueError("Versão, termos ou dicionário do CMS divergentes.")


def _database():
    import duckdb

    return duckdb.connect(config=dict(threads=1, autoinstall_known_extensions=False,
                                      autoload_known_extensions=False))


def _candidate(db, snapshot):
    raw = db.read_csv(str(snapshot.directory / CSV), header=True, all_varchar=True,
                      delimiter=",", quotechar='"', escapechar='"', sample_size=-1)
    if raw.columns != [name for _, name, _ in FIELDS]:
        raise ValueError("Cabeçalho do CSV do CMS divergente.")
    projection = []
    for name, original, dtype in FIELDS:
        value = f'"{original}"'
        if dtype == "DATE":
            value = f"strptime({value}, '%m/%d/%Y')"
        projection.append(f"{value}::{dtype} AS {name}")
    return raw.project(", ".join(projection))


def _parquet(snapshot):
    return snapshots.dataset_root(SOURCE) / "prepared" / snapshot.id / PARQUET


def _validate(db, snapshot, path):
    payments = db.read_parquet(str(path))
    if list(zip(payments.columns, map(str, payments.types))) != [
        (name, dtype) for name, _, dtype in FIELDS
    ]:
        raise ValueError("Estrutura do Parquet do CMS divergente.")
    payments.create_view("cms_general_payments", replace=True)
    if db.execute("""
        SELECT 1 FROM (
            (SELECT * FROM cms_general_payments EXCEPT ALL SELECT * FROM candidate)
            UNION ALL
            (SELECT * FROM candidate EXCEPT ALL SELECT * FROM cms_general_payments)
        ) LIMIT 1
    """).fetchall():
        raise ValueError("Registros do Parquet do CMS divergem do CSV de origem.")
    [(rows, keys, in_scope, payers, natures)] = db.execute("""
        SELECT count(*), count(DISTINCT record_id),
               count(*) FILTER (WHERE program_year = ? AND recipient_state = ?
                   AND year(payment_date) = ? AND publication_date = ?::DATE),
               count(DISTINCT payer_id), count(DISTINCT payment_nature)
        FROM cms_general_payments
    """, [PARAMETERS["program_year"], PARAMETERS["recipient_state"], PARAMETERS["program_year"],
          PARAMETERS["publication_date"]]).fetchall()
    if rows != ROWS or keys != ROWS or in_scope != ROWS:
        raise ValueError("Contagem, chave ou cobertura do recorte do CMS divergente.")
    return dict(snapshot_id=snapshot.id, rows=rows, payers=payers, natures=natures,
                parquet_bytes=path.stat().st_size, parquet_sha256=snapshots.sha256(path))


def prepare(snapshot_id):
    snapshot = snapshots.read_snapshot(SOURCE, snapshot_id, verify=True)
    _check_source(snapshot)
    path = _parquet(snapshot)
    releases = path.parent.parent
    releases.mkdir(parents=True, exist_ok=True)
    with _database() as db:
        candidate = _candidate(db, snapshot)
        candidate.create_view("candidate")
        if not path.parent.exists():
            with TemporaryDirectory(prefix=".preparing-", dir=releases) as temporary:
                staging = Path(temporary)
                candidate.order("record_id").write_parquet(str(staging / PARQUET), compression="zstd")
                _validate(db, snapshot, staging / PARQUET)
                try:
                    staging.rename(path.parent)
                except OSError as exc:
                    if exc.errno not in (errno.EEXIST, errno.ENOTEMPTY):
                        raise
        result = _validate(db, snapshot, path)
    snapshots.publish_pointer(snapshot)
    return result


def validate():
    snapshot = snapshots.current_snapshot(SOURCE, verify=True)
    _check_source(snapshot)
    with _database() as db:
        _candidate(db, snapshot).create_view("candidate")
        return _validate(db, snapshot, _parquet(snapshot))


def connect():
    """Open the offline cms_general_payments DuckDB view."""
    path = _parquet(snapshots.current_snapshot(SOURCE))
    db = _database()
    try:
        db.read_parquet(str(path)).create_view("cms_general_payments")
    except Exception:
        db.close()
        raise
    return db
