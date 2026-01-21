import geopandas as gpd
from util import read_geodataframe

class NetworkRelatedException(Exception):
    pass

METEO_VARIABLES = [
    "temperature_2m",
    "cloud_cover",
    "cloud_cover_low",
    "cloud_cover_mid",
    "cloud_cover_high",
    "weather_code", # TODO: Revise the model to leave this one alone when binning, because binning a WMO code as a float is BS
    "apparent_temperature",
    "wind_speed_100m",
]

locations: gpd.GeoDataFrame = None

def get_locations():
    return locations

def load_locations():
    global locations
    if locations is not None: return
    locations = read_geodataframe("cities.geojson")
    locations = locations.set_crs(epsg=3857, allow_override=True)
    locations = locations.to_crs(epsg=4326)
    locations = locations.explode()