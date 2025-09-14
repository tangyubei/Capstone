import logging
from sqlalchemy import MetaData, Table
from sqlalchemy.dialects.mysql import insert as mysql_insert
import pandas as pd

log = logging.getLogger(__name__)

def insert_ignore(pandas_sqltable, conn, keys, data_iter):
    rows = [dict(zip(keys, row)) for row in data_iter]
    if not rows:
        return
    meta = MetaData()
    sa_table = Table(pandas_sqltable.name, meta, schema=pandas_sqltable.schema, autoload_with=conn)
    stmt = mysql_insert(sa_table).values(rows).prefix_with("IGNORE")
    conn.execute(stmt)

class ETLProcessor:
    def __init__(self, engine):
        self.engine = engine

    def load(self):
        cities_pd = pd.read_parquet("parquet/cities.df.parquet")
        genus_pd  = pd.read_parquet("parquet/genus.df.parquet")

        with self.engine.begin() as conn:
            cities_pd.to_sql("cities", conn, if_exists="append", index=False, method=insert_ignore, chunksize=1000)
            log.info("Loaded cities table: final shape: %s", cities_pd.shape)

            genus_pd.to_sql("tree_name", conn, if_exists="append", index=False, method=insert_ignore, chunksize=1000)
            log.info("Loaded tree_name table: final shape: %s", genus_pd.shape)


    def process(self):
        self.load()
        log.info("Processed")
