# trees_etl.py
import pendulum
from airflow.sdk import dag, task
from airflow.providers.mysql.hooks.mysql import MySqlHook
from airflow.providers.common.sql.operators.sql import SQLExecuteQueryOperator
from sqlalchemy import create_engine
from trees_etl import ETLProcessor

@dag(
    schedule=None,
    start_date=pendulum.datetime(2025, 1, 1, tz="UTC"),
    catchup=False,
    tags=["trees"],
)
def trees_etl_dag():
    # in our `sql` file path, we can't use:
    # /opt/airflow/dags/colors/color_fruit_schema.sql
    # it won't allow it.
    # it's a hard stop at the `dags` directory.
    # this works: /colors/color_fruit_schema.sql
    trees_schema = SQLExecuteQueryOperator(
        task_id="trees_schema",
        sql="/sql/trees.sql",
        conn_id="mysql_trees", # attach to the mysql_color_fruit connection
    )

    @task()
    def run_trees_etl():
        hook = MySqlHook(mysql_conn_id="mysql_color_fruit")
        cnx = hook.get_conn()
        # hook -> connection -> engine
        engine = create_engine(hook.get_uri(), creator=lambda: cnx)
        # our file path accepts absolute paths (but not SQLExecuteQueryOperator)
        processor = ETLProcessor(engine)
        processor.process()
        engine.dispose()

    run_etl = run_trees_etl()
    trees_schema >> run_etl

trees_etl_dag()