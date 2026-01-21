from typing import TypedDict
from db import Query
import datetime as dt

class UpdateDemandRow(Query):
    def __init__(self):
        super().__init__(
"""UPDATE zoned_demand SET
    demand = %s,
    zone = %s,
    didpredict = %s
    WHERE time = %s
""",False,commit=True)
        
    def serialize_args(self, args):
        return [float(args[0]),int(args[1]),bool(args[2]),args[3]],None
    def process_result(self, cur):
        return None
    
class InsertDemandRow(Query):
    def __init__(self):
        super().__init__(
"""INSERT INTO zoned_demand
(   demand,
    zone,
    didpredict,
    time
    ) VALUES (%s,%s,%s,%s)
""",False,commit=True)
        
    def serialize_args(self, args):
        return [
            float(args[0]),
            int(args[1]),
            bool(args[2]),
            args[3]
        ],None
    def process_result(self, cur):
        return None

class CreateTable(Query):
    def __init__(self):
        super().__init__(
"""CREATE TABLE IF NOT EXISTS zoned_demand (
    demand DOUBLE PRECISION,
    zone INTEGER,
    didpredict BOOLEAN,
    time TIMESTAMP
)""",False,commit=True)
    def serialize_args(self, args):
        return None,None
    def process_result(self, cur):
        return None

class GetMissing(Query):
    def __init__(self):
        super().__init__(
"""
WITH expected_range AS (
    SELECT generate_series(
        %s, %s, '1 hour'::interval
    ) AS expected_time
)
SELECT er.expected_time, zd.didpredict AS missingtime
FROM expected_range er
LEFT JOIN
    zoned_demand zd ON er.expected_time = zd.time
WHERE
    zd.time is NULL OR zd.didpredict IS TRUE
ORDER BY
    missingtime
""",False)
    
    def serialize_args(self, args):
        return args,None

    def process_result(self, cur) -> list[tuple[dt.datetime,bool]]:
        return cur.fetchall()


class Queries(TypedDict):
    update:UpdateDemandRow
    insert:InsertDemandRow
    create_table:CreateTable
    get_missing:GetMissing

QUERIES:Queries = dict(
    update=UpdateDemandRow(),
    insert=InsertDemandRow(),
    create_table=CreateTable(),
    get_missing=GetMissing()
)