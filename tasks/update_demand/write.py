import pandas as pd
import datetime as dt
from db import r,p
from .utils import METEO_VARIABLES
from .queries import QUERIES
import traceback

def write_data(predicted:pd.DataFrame,start:dt.datetime,end:dt.datetime):
    missing = QUERIES["get_missing"].execute(start,end)
    try:
        for date,isthere in missing:
            for index,row in predicted[predicted["time"] == date].iterrows(): #TODO: check whether end is inclusive or not
                QUERIES["update" if isthere else "insert"].execute(row["demand"],row["Zone"],row["didpredict"],row["time"])
        p.commit()
    except Exception as e:
        p.rollback()
        # TODO: Cache
        traceback.print_exc()