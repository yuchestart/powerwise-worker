import geopandas as gpd
import pandas as pd
import datetime as dt
import requests
import numpy as np
import os
import time
from db import r
from .utils import NetworkRelatedException, load_locations, get_locations
import json
import traceback

#region apiurl
API_URL = os.getenv("OPEN_METEO_API_URL")
API_KEY = os.getenv("OPEN_METEO_API_KEY")


def get_weather_for_location(lat:float,lon:float,start:dt.datetime,end:dt.datetime,savekey:str):
    for _ in range(5):
        try:
            url = API_URL.format(
                apikey=API_KEY,
                lat=lat,
                lon=lon,
                start=start.strftime("%Y-%m-%d"),
                end=end.strftime("%Y-%m-%d")
            )
            response = requests.get(url)
            if response.status_code != 200:
                if response.status_code == 429:
                    print("Rate limit reached")
                    raise NetworkRelatedException
            data = response.json()
            df:dict = data["hourly"]
            df["wind_speed_100m"] = [(v80 * np.pow(1.25, np.log(v120/v80)/np.log(120/80))) if v80 != 0 else 0 for v80 , v120 in zip(df["wind_speed_80m"],df["wind_speed_120m"])]
            del df["wind_speed_120m"]
            del df["wind_speed_80m"]
            return [dict(zip(df.keys(),values)) for values in zip(*df.values())]
        except (requests.exceptions.ConnectTimeout,requests.exceptions.Timeout,requests.exceptions.ReadTimeout):
            print(lat,lon,start,end)
            print("Timed out, retrying...")
            time.sleep(10)
            continue
        except KeyboardInterrupt as e:
            return False
        except Exception as e:
            traceback.print_exc()
            return False

def get_weather(start:dt.datetime,end:dt.datetime,savekey:str):
    load_locations()
    rows:list[dict] = []
    idx = 0
    for key in r.hkeys(savekey+":weather-save"):
        rows.append(json.loads(r.hget(savekey+":weather-save",key)))
        idx = int(key.split("-")[-1])+1
    i = 0
    for row in get_locations()[idx:].itertuples():
        print(row.geometry,i:=i+1)
        geom = row.geometry
        df = get_weather_for_location(geom.y,geom.x,start,end,savekey)
        if not df:
            r.hmset(savekey+":weather-save",dict((f"weather-save-{i}",json.dumps(value)) for i,value in enumerate(rows)))
            raise Exception
        param = row._asdict()
        del param["Index"]
        param["geometry"] = (geom.x,geom.y)
        df1 = [dict(**param,**v) for v in df]
        # Transpose everything
        rows.extend(df1)
    df = pd.DataFrame(rows)
    df["time"] = pd.to_datetime(df["time"])
    return df