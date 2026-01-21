from celery import shared_task
from .save import clear_save_keys,get_save_key
from db import r
from .utils import NetworkRelatedException, load_locations, locations
import datetime as dt
from .weather import get_weather
from .demand import get_demand
from .processing import process_data
from .model import predict_data
from .write import write_data
from .queries import QUERIES
import warnings
import pandas as pd
warnings.simplefilter(action='ignore', category=pd.errors.PerformanceWarning)

@shared_task(
    name="tasks.update_demand",
    autoretry_for=(Exception,),
    retry_kwargs={'max_retries':5},
    retry_backoff=True,
    retry_backoff_max=600,
    retry_jitter=True
)
def update_demand_model():
    print("Dispatched")
    QUERIES["create_table"].execute()
    now = dt.datetime.combine(dt.datetime.date(dt.datetime.now()),dt.time.min)
    clear_save_keys(now)
    load_locations()
    start = now - dt.timedelta(14)
    end = now + dt.timedelta(7)
    savekey = get_save_key(now)
    # Get data
    weather = get_weather(start,end,savekey)
    demand = get_demand(start,end,savekey)
    print(weather.shape,demand.shape)
    processed = process_data(weather,demand)
    predicted = predict_data(processed)
    print(demand.shape,weather.shape,processed.shape,predicted.shape)
    write_data(predicted,start,end)
