import geopandas
import pandas
import pytest
from pydantic_core import from_json

from stormpiper.src import loading
from stormpiper.tests.data import _base


def fake_zonal_stats(*, zones, join_id, **kwargs):
    """Stands in for Earth Engine: one row for each land area it is asked for."""
    features = from_json(zones)["features"]
    return pandas.DataFrame([{join_id: f["properties"][join_id]} for f in features])


@pytest.mark.parametrize("n_areas", [1, 10, 25])
def test_loading_covers_each_land_area_once(monkeypatch, n_areas):
    monkeypatch.setattr(loading, "login", lambda: True)
    monkeypatch.setattr(loading.loading, "zonal_stats", fake_zonal_stats)
    land = geopandas.read_file(_base.datadir / "lgu_boundary.geojson").head(n_areas)

    df = loading.compute_loading_zonal_stats(lgu_boundary=land)

    assert sorted(df["node_id"]) == sorted(land["node_id"])
