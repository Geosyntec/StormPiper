import logging
from functools import lru_cache

from pydantic_core import from_json, to_json

from stormpiper.core.config import settings, stormpiper_path
from stormpiper.core.utils import sort_keys

from .ee import Image
from .loading import get_loading_layers

logging.basicConfig(level=settings.LOGLEVEL)
logger = logging.getLogger(__name__)


def _init_url(layer_spec):  # pragma: no cover
    logger.debug("calling _init_url")
    return __init_url(layer_spec_json=to_json(sort_keys(layer_spec)).decode())


@lru_cache
def __init_url(layer_spec_json):  # pragma: no cover
    logger.debug("calling __init_url")
    layer_spec = from_json(layer_spec_json)
    eeObject = layer_spec.get("layer", {}).get("eeObject")
    visParams = layer_spec.get("layer", {}).get("visParams")

    if not eeObject and visParams:  # pragma: no cover
        return layer_spec

    image = Image(eeObject).selfMask()

    map_id_dict = image.getMapId(visParams)
    url = map_id_dict["tile_fetcher"].url_format
    layer_spec["layer"]["url"] = url
    layer_spec["layer"]["image"] = image

    return layer_spec


@lru_cache
def _init_layers():  # pragma: no cover
    logger.debug("calling _init_layers")
    layer_json = stormpiper_path / "data" / "ee" / "layers.json"

    raw_layers = from_json(layer_json.read_bytes())
    raw_layers.update(
        {
            # "tnc_runoff_mm": {
            #     "sourceName": "City of Tacoma",
            #     # "units": "°C",
            #     # "description": "Evening temperature measurements",
            #     "safe_name": "tnc_runoff_mm",
            #     "layer": {
            #         "eeObject": "projects/ee-tacoma-watershed/assets/raster/tnc_runoff_mm",
            #         "visParams": {
            #             "min": 0,
            #             "max": 600,
            #             "palette": [
            #                 "#4575b4",
            #                 "#91bfdb",
            #                 "#e0f3f8",
            #                 "#ffffbf",
            #                 "#fee090",
            #                 "#fc8d59",
            #                 "#d73027",
            #             ],
            #             "opacity": 0.8,
            #             "name": "tnc_runoff_mm",
            #         },
            #     },
            # },
            "TNC_80s_runoff_mm": {
                "sourceName": "City of Tacoma",
                # "units": "°C",
                # "description": "Evening temperature measurements",
                "safe_name": "TNC_80s_runoff_mm",
                "layer": {
                    "eeObject": "projects/ee-stormwaterheatmap/assets/production/Mean_Annual_Q_4_epochs",
                    "visParams": {
                        "bands": "runoff_1980s",
                        "min": 0,
                        "max": 600,
                        "palette": [
                            "#4575b4",
                            "#91bfdb",
                            "#e0f3f8",
                            "#ffffbf",
                            "#fee090",
                            "#fc8d59",
                            "#d73027",
                        ],
                        "opacity": 0.8,
                        "name": "TNC_80s_runoff_mm",
                    },
                },
            },
            # "tnc_tss_ug_L": {
            #     "sourceName": "City of Tacoma",
            #     # "units": "°C",
            #     # "description": "Evening temperature measurements",
            #     "safe_name": "tnc_tss_ug_L",
            #     "layer": {
            #         "eeObject": "projects/ee-tacoma-watershed/assets/raster/tnc_tss_ug_L",
            #         "visParams": {
            #             "min": 0,
            #             "max": 1e5,
            #             "palette": [
            #                 "#4575b4",
            #                 "#91bfdb",
            #                 "#e0f3f8",
            #                 "#ffffbf",
            #                 "#fee090",
            #                 "#fc8d59",
            #                 "#d73027",
            #             ],
            #             "opacity": 0.8,
            #             "name": "tnc_tss_ug_L",
            #         },
            #     },
            # },
        }
    )
    layer_dict = {}

    # for name, layer_spec in raw_layers.items():
    #     try:
    #         layer_dict[name] = _init_url(layer_spec)
    #     except Exception as e:  # pragma: no cover
    #         logger.exception(f"ERROR loading layer {name}")
    #         continue

    # TSS = layer_dict["tnc_tss_ug_L"]["layer"]["image"]
    # Q = layer_dict["tnc_runoff_mm"]["layer"]["image"]
    # load = (
    #     TSS.divide(1000)  # convert => mg/l
    #     .multiply(Q)  # convert => mg/sqm
    #     .rename("TSS_mg_sqm")
    #     .selfMask()
    # )

    # url = load.getMapId(
    #     {
    #         "min": 0,
    #         "max": 1e5,
    #         "palette": [
    #             "#4575b4",
    #             "#91bfdb",
    #             "#e0f3f8",
    #             "#ffffbf",
    #             "#fee090",
    #             "#fc8d59",
    #             "#d73027",
    #         ],
    #         "opacity": 0.8,
    #         "name": "TSS_mg_sqm",
    #     },
    # )["tile_fetcher"].url_format
    # layer_dict["TSS_mg_sqm"] = {
    #     "safe_name": "TSS_mg_sqm",
    #     "layer": {"url": url, "image": load},
    # }

    runoff_path = settings.EE_RUNOFF_PATH
    concentration_path = settings.EE_COC_PATH

    load_layer_dict = get_loading_layers(runoff_path, concentration_path)

    layer_dict.update(load_layer_dict)

    return layer_dict


@lru_cache
def _init_tile_registry():  # pragma: no cover
    logger.debug("calling _init_tile_registry")

    tile_registry = {}

    tile_registry["esri"] = (
        "https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}"
    )
    tile_registry["carto-db"] = (
        "https://cartodb-basemaps-{s}.global.ssl.fastly.net/light_all/{z}/{x}/{y}.png"
    )

    layers = _init_layers()

    for spec in layers.values():
        name = spec.get("safe_name")
        url = spec.get("layer", {}).get("url")
        if name and url:  # pragma: no branch
            tile_registry[name] = url

    return tile_registry


def get_layers():  # pragma: no cover
    logger.debug("calling get_layers")
    return _init_layers()


def get_tile_registry():  # pragma: no cover
    logger.debug("calling get_tile_registry")
    return _init_tile_registry()
