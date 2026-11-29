"""Publish the pilot's two native ICOADS grids with their OPeNDAP references."""

from datetime import date
from pathlib import Path
from shutil import copyfile

from . import snapshots


SOURCE = "icoads"
PARAMETERS = dict(
    release="3.0.0", grid="2-degree Enhanced", variable="sst", statistics=["mean", "nobs"],
    first_month="2005-01", last_month="2014-12", latitude=[-35, -15], longitude_east=[311, 331],
    pilot_date="2026-11-29", attribution="ICOADS monthly summaries, distributed by NOAA PSL",
    adaptation="Regional and temporal subset from NCSS, retained as delivered.",
    original="https://doi.org/10.5065/D6V40SFD",
)
FILES = {
    "sst.mean.nc": (61_532, "805ac0d72c80a8ec409b3b60e09c23ca19407a563b1933327e711f84fd8b26c0"),
    "sst.nobs.nc": (61_580, "d15db9d3f41885f78a5d37caa0edb4b56afb11798c0ab1bf515fc3cfc26183e8"),
    "sst.mean.ascii": (124_787, "07cbc194e039647035a47dfa6fffdca719acb0682ca0d770b030f046e65b330b"),
    "sst.nobs.ascii": (124_787, "fac3070455c952ff538937b98042d728954c41d7164615ef1ec362db7cb2ce43"),
    "sst.mean.das": (2_163, "4f73b164245c1e560ceb3cb23bcfd2a17b72f5e5f47787dddf37eef53f29747d"),
    "sst.nobs.das": (2_215, "58c5964b2e01de8bf4767c6ce5a10b9cc9b520673070acd553ed3a2229e68f97"),
}


def _url(name):
    base = "https://psl.noaa.gov/thredds"
    stem, extension = name.rsplit(".", 1)
    path = f"Datasets/icoads/2degree/enh/{stem}.nc"
    if extension == "nc":
        return (f"{base}/ncss/grid/{path}?var=sst&north=-15&south=-35&west=311&east=331"
                "&time_start=2005-01-01T00:00:00Z&time_end=2014-12-01T00:00:00Z&accept=netcdf")
    url = f"{base}/dodsC/{path}.{extension}"
    if extension == "ascii":
        url += "?sst%5B2460:1:2579%5D%5B52:1:62%5D%5B155:1:165%5D"
    return url


def configure(parser):
    parser.add_argument("--from-directory", type=Path, required=True,
                        help="Pasta com os seis arquivos do piloto ICOADS de 29/11/2026.")


def _check_file(entry):
    name = entry["name"]
    if (entry["bytes"], entry["sha256"]) != FILES[name] or entry["url"] != _url(name):
        raise ValueError(f"Arquivo fora da edição fixada do ICOADS: {name}.")


def acquire(args):
    def collect(directory):
        for name in FILES:
            path = directory / name
            copyfile(args.from_directory / name, path)
            entry = dict(name=name, url=_url(name), bytes=path.stat().st_size, sha256=snapshots.sha256(path))
            _check_file(entry)
            yield entry

    return snapshots.acquire(SOURCE, PARAMETERS, collect)


def _validate(snapshot):
    import numpy as np
    from scipy.io import netcdf_file

    if snapshot.parameters != PARAMETERS or {f["name"] for f in snapshot.files} != FILES.keys():
        raise ValueError("Recorte ou inventário ICOADS divergente.")
    for entry in snapshot.files:
        _check_file(entry)

    months = [(date(y, m, 1) - date(1800, 1, 1)).days for y in range(2005, 2015) for m in range(1, 13)]
    axes = dict(time=months, lat=range(-15, -36, -2), lon=range(311, 332, 2))
    grids = {}
    for stat, unit in (("mean", b"degC"), ("nobs", b"observations")):
        # NCSS already unpacked SST to floats but retained the original packing attributes.
        with netcdf_file(snapshot.directory / f"sst.{stat}.nc", mmap=False, maskandscale=False) as source:
            data = source.variables["sst"]
            if (data.dimensions != tuple(axes) or data.units != unit or
                    source.variables["time"].units != b"days since 1800-1-1 00:00:0.0" or
                    any(not np.array_equal(source.variables[k][:], v) for k, v in axes.items())):
                raise ValueError(f"Eixos ou unidades divergentes em sst.{stat}.nc.")
            grids[stat] = data[:].copy()
    mean, nobs = grids["mean"], grids["nobs"]
    observed = ~np.isnan(mean)
    counts = nobs[observed]
    if (not np.array_equal(observed, ~np.isnan(nobs)) or not np.isfinite(mean[observed]).all()
            or not np.isfinite(counts).all() or not np.all((counts >= 1) & (counts == np.floor(counts)))):
        raise ValueError("Lacunas ou observações inválidas no recorte ICOADS.")
    return dict(snapshot_id=snapshot.id, months=len(months), cells=len(axes["lat"]) * len(axes["lon"]),
                observed=int(observed.sum()), missing=int((~observed).sum()), observations=int(counts.sum(dtype="int64")))


def prepare(snapshot_id):
    snapshot = snapshots.read_snapshot(SOURCE, snapshot_id, verify=True)
    result = _validate(snapshot)
    snapshots.publish_pointer(snapshot)
    return result


def validate():
    return _validate(snapshots.current_snapshot(SOURCE, verify=True))
