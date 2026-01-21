import pandas as pd
import xgboost as xgb

model: xgb.Booster = None

def load_model():
    global model
    if model is not None: return
    model = xgb.Booster()
    model.load_model("./temp/demand-pred-1y.json") #TODO: Make this ready for production

def predict_data(df:pd.DataFrame):
    load_model()
    
    df1 = df.copy()

    topredict = df1[df1["demand"].isna()].copy() #TODO: Convet all dtypes to int32
    df1["didpredict"] = df1["demand"].isna()
    X = topredict.drop(["demand","time"],axis=1)[model.feature_names] # Reorder things because it needs that ig

    dX = xgb.DMatrix(X)
    pred = model.predict(dX)
    
    topredict["demand"] = pred
    df1.set_index(["Zone","time"])
    topredict.set_index(["Zone","time"])
    df1.update(topredict)
    
    df1.reset_index()
    return df1