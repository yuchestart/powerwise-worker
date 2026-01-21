from db import r
import datetime as dt

def clear_save_keys(nowdate):
    now = nowdate.strftime("%Y-%m-%d")
    key:str
    for key in r.scan_iter("task-updatedemand-savepoint:*"):
        splot = key.split(":")
        if splot[1] == now:
            continue
        r.delete(key)

def get_save_key(nowdate):
    now = nowdate.strftime("%Y-%m-%d")
    return f"task-updatedemand-savepoint:{now}"