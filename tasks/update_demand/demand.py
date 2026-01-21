import pandas as pd
import datetime as dt
import requests
import numpy as np
import os
from db import r
from .utils import NetworkRelatedException
import json
import time

API_KEY = os.getenv("EIA_API_KEY")
URL = os.getenv("EIA_API_URL")


def get_demand(start:dt.datetime,end:dt.datetime,savekey:str) -> pd.DataFrame:
    facets = "&facets[parent][]=MISO"
    offset = 0
    startoffset = 0
    rows = []
    for key in r.hkeys(savekey+":demand-save"):
        rows.extend(json.loads(r.hget(savekey+":demand-save",key)))
        offset = int(key.split("-")[1])+5000
    try:
        while True:
            url = URL.format(
                route="electricity/rto",
                datatype="region-sub-ba-data",
                start=start.strftime("%Y-%m-%dT%H"),
                end=end.strftime("%Y-%m-%dT%H"),
                key=API_KEY,
                offset=offset,
                facets=facets)
            response = requests.get(url)
            if response.status_code != 200:
                if response.status_code == 429:
                    raise NetworkRelatedException
                time.sleep(10)
                continue
            content = response.json()
            if len(content["response"]["data"]) == 0:
                break
            rows.extend(content["response"]["data"])
            if len(content["response"]["data"]) == 5000:
                offset += 5000
            else:
                break
    except Exception:
        r.hset(savekey+":demand-save",f"{startoffset}-{offset}",json.dumps(rows))
        raise Exception
    finaldf = pd.DataFrame(rows)
    finaldf.rename(dict(period="time"),inplace=True,axis=1)
    finaldf['time'] = pd.to_datetime(finaldf["time"])
    return finaldf