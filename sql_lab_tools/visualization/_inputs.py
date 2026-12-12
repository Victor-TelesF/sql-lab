"""Seleção de colunas e validação das estruturas recebidas pelo módulo."""

from collections.abc import Sequence
from numbers import Integral

import numpy as np
import pandas as pd
import polars as pl


FRAMES = (pd.DataFrame, pl.DataFrame)
SERIES = (pd.Series, pd.Index, pl.Series)
_REAL_TYPES = {"boolean", "integer", "floating", "mixed-integer-float", "decimal", "empty"}
_LABEL_TYPES = {
    "string", "unicode", "datetime64", "datetime", "date", "timedelta64", "timedelta",
}


def column(data, value, name):
    if isinstance(data, FRAMES):
        if not isinstance(value, str):
            raise TypeError(f"Informe o nome da coluna {name} como texto.")
        if value not in data.columns:
            raise ValueError(f"Coluna inexistente: {value!r}.")
        series = data[value]
        if isinstance(series, FRAMES):
            raise ValueError(f"A coluna {value!r} deve identificar uma única série.")
        return series
    if data is not None:
        raise TypeError("Use um DataFrame materializado em data ou passe as séries diretamente.")
    return value


def array(value, name, *, ndim=1, numeric=True, gaps=False):
    if isinstance(value, (pd.Series, pd.Index)):
        values = value.to_numpy()
    elif isinstance(value, pl.Series):
        values = value.to_numpy()
    elif isinstance(value, (np.ndarray, Sequence)) and not isinstance(value, (str, bytes)):
        values = np.asanyarray(value)
    elif np.isscalar(value) and (ndim is None or ndim == 0):
        values = np.asarray(value)
    else:
        raise TypeError(f"{name} deve ser uma série ou um array materializado; tipo: {type(value).__name__}.")

    if ndim is not None and values.ndim != ndim:
        raise ValueError(f"{name} deve ter {ndim} dimensão(ões); recebeu forma {values.shape}.")
    if not values.size:
        raise ValueError(f"{name} deve conter pelo menos um valor.")
    if np.ma.isMaskedArray(values):
        if np.any(np.ma.getmask(values)):
            if values.dtype.kind in "biuf":
                values = values.astype(float, copy=False).filled(np.nan)
            else:
                values = values.astype(object).filled(None)
        else:
            values = np.asarray(values)

    kind = values.dtype.kind
    if kind == "O":
        inferred = pd.api.types.infer_dtype(values.ravel(), skipna=True)
        if inferred in _REAL_TYPES:
            missing = pd.isna(values)
            if missing.any():
                values = np.where(missing, np.nan, values)
            values = values.astype(float)
            kind = "f"
        elif not numeric and inferred in _LABEL_TYPES:
            if pd.isna(values).any():
                raise ValueError(f"{name} contém coordenadas ou categorias ausentes.")
            return values
    if kind in "biuf":
        finite = np.isfinite(values)
        if gaps == "undefined":
            return values if finite.all() else np.where(finite, values, np.nan)
        if not finite.all() and (
            not gaps or np.isinf(values).any() or (gaps != "matrix" and not finite.any())
        ):
            qualifier = "finitos ou lacunas NaN, com ao menos um valor finito" if gaps else "finitos"
            raise ValueError(f"{name} deve conter valores {qualifier}.")
        return values
    if not numeric and kind in "UMm":
        if kind != "U" and np.isnat(values).any():
            raise ValueError(f"{name} contém datas ou durações ausentes.")
        return values
    qualifier = "números reais" if numeric else "números reais, datas ou categorias de texto"
    raise ValueError(f"{name} deve conter {qualifier}.")


def vector(data, value, name, **options):
    return array(column(data, value, name), name, **options)


def aligned(*values):
    if any(len(value) != len(values[0]) for value in values[1:]):
        raise ValueError("As séries devem ter o mesmo comprimento.")
    return values


def matrix(data, name, *, gaps=True):
    if isinstance(data, FRAMES):
        if not len(data.columns):
            raise ValueError(f"{name} deve conter pelo menos uma coluna.")
        columns = data.items() if isinstance(data, pd.DataFrame) else (
            (series.name, series) for series in data.get_columns()
        )
        values = np.column_stack([
            array(series, key, gaps="matrix" if gaps is True else gaps)
            for key, series in columns
        ])
    else:
        values = data
    return array(values, name, ndim=2, gaps=gaps)


def coordinates(data, x, y, *, numeric=False, gaps=False):
    return aligned(vector(data, x, "x", numeric=numeric), vector(data, y, "y", gaps=gaps))


def multiple_series(value):
    if isinstance(value, np.ndarray) and value.ndim == 2:
        return list(value)
    if isinstance(value, Sequence) and len(value):
        first = value[0]
        if isinstance(first, (Sequence, np.ndarray, *SERIES)) and not isinstance(first, (str, bytes)):
            return value
    return (value,)


def series(data, x, y, *, gaps=False):
    xs = vector(data, x, "x", numeric=False)
    if isinstance(data, FRAMES):
        keys = (y,) if isinstance(y, str) else y
        if not isinstance(keys, Sequence) or not keys:
            raise ValueError("Informe uma ou mais colunas em y.")
        ys = [vector(data, key, "y", gaps=gaps) for key in keys]
        labels = list(keys)
    else:
        sources = multiple_series(y)
        ys = [array(row, "y", gaps=gaps) for row in sources]
        labels = [getattr(row, "name", None) for row in sources]
    aligned(xs, *ys)
    return xs, ys, labels


def named_labels(labels, defaults):
    if labels is None:
        return defaults
    if (not isinstance(labels, Sequence) or isinstance(labels, str)
            or len(labels) != len(defaults)
            or any(not isinstance(label, str) for label in labels)):
        raise ValueError("Informe uma sequência com um rótulo por série ou função.")
    return labels


def grid(x, y, z, *, z_name="z", gaps=True, min_size=2):
    zs = matrix(z, z_name, gaps=gaps)
    xs, ys = array(x, "x", ndim=None), array(y, "y", ndim=None)
    if min(zs.shape) < min_size:
        raise ValueError(f"{z_name} deve ter pelo menos {min_size} linhas e colunas.")
    if xs.ndim == ys.ndim == 1 and (len(ys), len(xs)) == zs.shape:
        xx, yy = np.meshgrid(xs, ys, copy=False)
        return xx, yy, zs
    if xs.ndim == ys.ndim == 2:
        try:
            return np.broadcast_to(xs, zs.shape), np.broadcast_to(ys, zs.shape), zs
        except ValueError:
            pass
    raise ValueError(f"x e y devem ser vetores de eixos ou grades compatíveis com {z_name} {zs.shape}.")


def domain(value, name):
    bounds = array(value, name)
    if bounds.shape != (2,) or bounds[0] >= bounds[1]:
        raise ValueError(f"{name} deve conter dois limites finitos em ordem crescente.")
    return tuple(map(float, bounds))


def samples(value, name):
    if isinstance(value, bool) or not isinstance(value, Integral) or value < 2:
        raise ValueError(f"{name} deve ser um inteiro maior ou igual a 2.")
    return int(value)


def evaluate(func, *coordinates, vectorized):
    if not callable(func):
        raise TypeError("Informe uma função Python que possa ser chamada.")
    with np.errstate(divide="ignore", invalid="ignore", over="ignore", under="ignore"):
        if vectorized:
            result = func(*coordinates)
        else:
            result = np.asarray([
                func(*values) for values in zip(*(coord.flat for coord in coordinates))
            ]).reshape(coordinates[0].shape)
    if result is None:
        result = np.nan
    values = array(result, "resultado da função", ndim=None, gaps="undefined")
    try:
        return np.broadcast_to(values, coordinates[0].shape)
    except ValueError as error:
        raise ValueError("O resultado da função deve ser compatível com a grade avaliada.") from error
