import pandas as pd
import numpy as np
import datetime as dt
import requests
import os
import time

from util import read_dataframe

from .utils import get_locations, METEO_VARIABLES


constraints: pd.DataFrame = None

ZONE_CORR = dict(
    LRZ1="0001",
    LRZ2="0027",
    LRZ3="0035",
    LRZ4="0004",
    LRZ5="0035",
    LRZ6="0006",
    LRZ7="0027",
    LRZ8="8910",
    LRZ9="8910",
    LRZ10="8910",
)

def load_constraints():
    global constraints
    if constraints is not None:
        return
    constraints = read_dataframe("citytemps-constraints.csv")


def binify(df: pd.DataFrame, column: str, mn: float, mx: float, sp: float):
    POP_COLUMN = "POP2007"

    def bin(df):
        current = mn
        first = True
        ret = {}
        ret[f"{column}_bottomoutlier"] = [df[POP_COLUMN][df[column] < current].sum()]
        ret[f"{column}_min"] = df[column].min()
        ret[f"{column}_topoutlier"] = [df[POP_COLUMN][df[column] > mx].sum()]
        ret[f"{column}_max"] = [df[column].max()]
        ret[f"{column}_mean"] = [df[column].mean()]
        while current < mx:
            bottom_mask = (df[column] >= current) if first else (df[column] > current)
            if first:
                first = False
            ret[f"{column}_{current}"] = [
                df[POP_COLUMN][bottom_mask & (df[column] <= current + sp)].sum()
            ]
            current += sp
        return pd.DataFrame(ret)

    raw = df.groupby(["Zone", "time"],dropna=False)[[POP_COLUMN, column]].apply(bin).reset_index()
    return (
        raw.groupby(["Zone", "time"],dropna=False)[raw.columns.drop(["Zone", "time"])]
        .sum()
        .reset_index()
    )


def bin_columns(df: pd.DataFrame):
    finaldf = None
    for column in METEO_VARIABLES:
        constraint = constraints.loc[column]
        newcolumns = binify(
            df, column, constraint["min"], constraint["max"], constraint["step"]
        ).drop(
            "level_2", axis=1
        )  # The binning operation creates a column column which can mess with merging, thus drop
        if finaldf is None:
            finaldf = newcolumns
        else:
            finaldf = pd.merge(finaldf, newcolumns, on=["Zone", "time"], how="left")
    return finaldf


def lag_columns(df: pd.DataFrame):
    df.sort_values(["Zone", "time"], inplace=True)
    laggedvars = [
        "demand",
        "temperature_2m",
        "weather_code",
        "apparent_temperature",
        "wind_speed_100m",
    ]
    for var in laggedvars:
        cols = df.filter(regex=f"^{var}").columns
        for col in cols:
            for day in range(1, 14 + 1):
                df[f"last-{day}-day-{col}"] = df.groupby(["Zone"],dropna=False)[col].shift(
                    periods=day
                )
    for var in laggedvars:
        cols = df.filter(regex=f"^{var}").columns
        for col in cols:
            for day in range(2, 14 + 1):
                df[f"rolling-{day}-{col}"] = (
                    df.groupby(["Zone"],dropna=False)[col].rolling(day).mean().reset_index()[col]
                )
    return df


def process_data(weather: pd.DataFrame, demand:pd.DataFrame):
    def agg(group):
        try:
            return group.mean()
        except (TypeError,ValueError):
            return group.iloc[-1]
    load_constraints()
    weather["Zone"] = weather["Zone"].apply(lambda x: ZONE_CORR[x])
    weather["Zone"] = weather["Zone"].astype(int)
    demand.rename(dict(subba="Zone",value="demand"),axis=1,inplace=True)
    demand["Zone"] = demand["Zone"].astype(int)
    print(demand['Zone'].unique())
    df = pd.merge(weather, demand[["Zone","time","demand"]], how="left", on=["time","Zone"])
    binned = bin_columns(df)
    binned = pd.merge(binned,demand[["Zone","time","demand"]],how="left",on=["Zone","time"])
    lagged = lag_columns(binned)
    lagged["day-of-year"] = lagged["time"].dt.year
    lagged["hour"] = lagged["time"].dt.hour
    return lagged.groupby(["time","Zone"],dropna=False).agg(agg).reset_index()
