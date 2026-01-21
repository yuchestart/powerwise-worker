import psycopg
import redis
from redis.typing import ResponseT
import os
import hashlib
from typing import *
from urllib.parse import urlparse

url = urlparse(os.getenv('DATABASE_URL'))

p: psycopg.Connection
r: redis.Redis

_TABLES = []


def register_table(func):
    _TABLES.append(func)


def init():
    global p, r
    p = psycopg.connect(
        host=url.hostname,
        dbname=url.path[1:],
        user=url.username,
        password=url.password,
        port=url.port,
    )
    r = redis.from_url(os.getenv("REDIS_URL"),decode_responses=True,
                       *({} if os.getenv("DEV")=="true" else {'ssl_cert_reqs':None}))


class Query:
    # TODO: Clean this up
    # One hell of a mess. 
    query: str
    query_hash: str
    do_cache: bool
    expire: int
    commit: bool

    def __init__(self, query: str, do_cache: bool = True, query_hash: str = "", expire: int = 0, commit:bool = False):
        self.query = query
        self.do_cache = do_cache
        self.query_hash = query_hash
        self.expire = expire
        self.commit = commit

    def serialize_args(self,args: tuple) -> tuple[tuple[Any], list[str]]:
        return args, map(str,args)
    def process_cache_result(self,result: ResponseT):
        return 
    def cache_result(self,result:Any)->Any:
        return
    
    def process_result(self,cur: psycopg.Cursor)->Any:
        return
    
    def invalidate(self):
        for key in r.scan_iter(f"{self.query_hash}:*"):
            r.delete(key)

    def execute(self, *args):
        if self.do_cache:
            return self.__execute_withcache(*args)
        else:
            return self.__execute_withoutcache(*args)

    def __execute_withoutcache(self, *args):
        processed, serialized = self.serialize_args(args)
        with p.cursor() as cur:
            cur.execute(self.query,processed)
            if self.commit:
                p.commit()
            return self.process_result(cur)

    def __execute_withcache(self, *args):
        processed, serialized = self.serialize_args(args)
        serialized = hashlib.sha256(("|".join(serialized)).encode()).digest().decode()
        key = f"{self.query_hash}:{serialized}"
        value = r.get(key)
        if value is not None:
            return self.process_cache_result(value)

        with p.cursor() as cur:
            cur.execute(self.query, processed)
            result = self.process_result(cur)
            r.set(key,self.cache_result(result))
            r.expire(key,self.expire)
            if self.commit:
                p.commit()
            return result