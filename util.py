import pandas as pd
import geopandas as gpd

def read_dataframe(fname:str)->pd.DataFrame:
    return pd.read_csv("temp/"+fname,index_col=0) # TODO: Replace for deployment

def read_geodataframe(fname:str)->gpd.GeoDataFrame:
    return gpd.read_file("temp/"+fname)

def read_file(fname:str) -> bytes:
    with open("temp/"+fname,"rb") as f:
        return f.read()