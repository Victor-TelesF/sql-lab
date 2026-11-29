"""Reconcile the installed ICOADS grids with the separately preserved OPeNDAP responses."""

from argparse import ArgumentParser, Namespace
from datetime import date
from pathlib import Path
import re
from shutil import copyfile
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from real_data import icoads, snapshots


def compare(directory, stat, units):
    import numpy as np
    from scipy.io import netcdf_file

    response = (directory / f"sst.{stat}.ascii").read_text()
    das = (directory / f"sst.{stat}.das").read_text().split("    sst {", 1)[1].split("}", 1)[0]
    scale = float(re.search(r"scale_factor ([^;]+);", das)[1])
    offset = float(re.search(r"add_offset ([^;]+);", das)[1])
    missing = int(re.search(r"_FillValue ([^;]+);", das)[1])
    assert f'units "{units}"' in das
    expected_axes = {
        "time": [(date(y, m, 1) - date(1800, 1, 1)).days for y in range(2005, 2015) for m in range(1, 13)],
        "lat": range(-15, -36, -2), "lon": range(311, 332, 2),
    }
    rows = re.findall(r"^\[(\d+)\]\[(\d+)\], (.+)$", response, re.M)
    assert len(rows) == 120 * 11
    reference = np.empty((120, 11, 11))
    for index, (month, lat, row) in enumerate(rows):
        assert (int(month), int(lat)) == divmod(index, 11)
        packed = [int(x) for x in row.split(",")]
        assert len(packed) == 11
        reference[int(month), int(lat)] = [np.nan if x == missing else x * scale + offset for x in packed]

    with netcdf_file(directory / f"sst.{stat}.nc", mmap=False, maskandscale=False) as grid:
        for key, expected in expected_axes.items():
            axis = re.search(rf"^sst\.{key}\[\d+\]\n([^\n]+)", response, re.M)
            coordinates = [float(value) for value in axis[1].split(",")]
            np.testing.assert_array_equal(coordinates, expected)
            np.testing.assert_array_equal(grid.variables[key][:], coordinates)
        sst = grid.variables["sst"]
        assert sst.units.decode() == units and sst.dimensions == ("time", "lat", "lon")
        np.testing.assert_allclose(sst[:], reference, rtol=0, atol=0.0001 if stat == "mean" else 0, equal_nan=True)
    return reference


def reference(directory):
    import numpy as np

    mean = compare(directory, "mean", "degC")
    count = compare(directory, "nobs", "observations")
    observed = np.isfinite(mean)
    np.testing.assert_array_equal(observed, np.isfinite(count))
    counts = count[observed]
    assert np.all((counts >= 1) & (counts == np.floor(counts)))
    monthly = observed.sum(axis=(1, 2))
    assert (monthly.min(), monthly.max()) == (76, 98)
    months_per_cell = observed.sum(axis=0)
    assert ((months_per_cell == 0).sum(), (months_per_cell == 120).sum()) == (19, 18)
    # January and July can be compared in each year, with some warmer Julys.
    paired = observed[::12] & observed[6::12]
    assert paired.any(axis=(1, 2)).all() and not paired.all()
    warmer = (mean[6::12] > mean[::12]).sum(axis=(1, 2))
    assert warmer.min() == 0 and warmer.max() > 0
    assert (observed & (count == 1)).sum() == 773
    assert (count >= 2).any(axis=(1, 2)).all()
    supported = np.where(count >= 2, mean, np.nan)
    for extreme in (np.nanmin, np.nanmax):
        changed = extreme(supported, axis=(1, 2)) != extreme(mean, axis=(1, 2))
        assert changed.any() and not changed.all()
    assert (observed.sum(), (~observed).sum(), counts.sum()) == (10_771, 3_749, 2_058_903)


def verify_snapshot(snapshot_id):
    from scipy.io import netcdf_file

    source = snapshots.read_snapshot("icoads", snapshot_id, verify=True)
    reference(source.directory)
    with TemporaryDirectory(prefix="icoads-") as temporary, patch.dict("os.environ", SQL_LAB_DATA_ROOT=temporary):
        args = Namespace(from_directory=source.directory)
        assert icoads.acquire(args) == source.id
        result = icoads.prepare(source.id)
        assert result == dict(snapshot_id=source.id, months=120, cells=121, observed=10_771, missing=3_749,
                              observations=2_058_903)
        pointer = snapshots.dataset_root("icoads") / "current"
        published_at = pointer.stat().st_mtime_ns
        assert icoads.acquire(args) == source.id
        assert icoads.prepare(source.id) == icoads.validate() == result

        def changed_candidate(stage):
            for entry in source.files:
                path = stage / entry["name"]
                copyfile(source.directory / path.name, path)
                if path.name == "sst.mean.nc":
                    with netcdf_file(path, mode="a", mmap=False, maskandscale=False) as grid:
                        grid.variables["sst"][0, 0, 5] += 1
                yield dict(entry, bytes=path.stat().st_size, sha256=snapshots.sha256(path))

        candidate = snapshots.acquire("icoads", source.parameters, changed_candidate)
        changed = snapshots.read_snapshot("icoads", candidate, verify=True)
        try:
            compare(changed.directory, "mean", "degC")
        except AssertionError as exc:
            assert "Mismatched elements" in str(exc)
        else:
            raise AssertionError("A comparação com OPeNDAP aceitou uma temperatura alterada.")
        for action, arg in ((icoads.prepare, candidate), (icoads.acquire, Namespace(from_directory=changed.directory))):
            try:
                action(arg)
            except ValueError as exc:
                assert "fora da edição fixada" in str(exc)
            else:
                raise AssertionError("O ICOADS aceitou um arquivo fora da edição.")
        assert pointer.stat().st_mtime_ns == published_at and icoads.validate() == result

        published = snapshots.current_snapshot("icoads")
        reference(published.directory)
        with (published.directory / "sst.nobs.ascii").open("ab") as stream:
            stream.write(b"x")
        try:
            icoads.validate()
        except ValueError as exc:
            assert "Arquivo divergente do manifesto" in str(exc)
        else:
            raise AssertionError("A validação aceitou uma alteração posterior à publicação.")
    return result


def run():
    result = icoads.validate()
    assert verify_snapshot(result["snapshot_id"]) == result
    return result


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", help="Verifica e reproduz o recorte antes da publicação.")
    args = parser.parse_args()
    print(verify_snapshot(args.snapshot) if args.snapshot else run())
