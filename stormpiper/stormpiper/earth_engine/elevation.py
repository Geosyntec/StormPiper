import ee

from .ee import Geometry, ImageCollection  # type: ignore


def get_elevation(long: float, lat: float) -> dict[str, float]:
    """mt_rainer = [-121.756163642, 46.85166326]"""

    point = Geometry.Point([long, lat])
    img = ImageCollection("USGS/3DEP/10m_collection").select("elevation").mosaic()
    elevation_meters = img.reduceRegion(
        ee.Reducer.first(),  # type: ignore
        point,
        scale=10,
    )

    return elevation_meters.getInfo()
