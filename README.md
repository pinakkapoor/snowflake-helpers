# snowflake-helpers

utility wrappers for snowflake that handle the stuff I do every day — connecting, running templated queries, bulk loading data, and checking schemas. wrote this because the raw snowflake connector is painful for repetitive work.

## install

```
pip install -e .
```

set these env vars:
```
SNOWFLAKE_ACCOUNT=your_account
SNOWFLAKE_USER=your_user
SNOWFLAKE_PASSWORD=your_password
SNOWFLAKE_WAREHOUSE=COMPUTE_WH
SNOWFLAKE_DATABASE=your_db
```

## usage

```python
from snowflake_helpers import SnowflakeConnection, QueryRunner, BulkLoader, SchemaInspector

# connect
conn = SnowflakeConnection()

# run queries
qr = QueryRunner(conn)
results = qr.run_template(
    "SELECT * FROM {{ table }} WHERE date >= '{{ start_date }}'",
    table='sales', start_date='2020-01-01'
)

# check row count
print(qr.row_count('sales'))

# bulk load a dataframe
loader = BulkLoader(conn)
loader.load_dataframe(df, 'my_table', if_exists='replace')

# compare schemas between staging and prod
inspector = SchemaInspector(conn)
diff = inspector.compare_schemas('STG_SALES', 'PROD_SALES')
print(diff)

# data quality check
dq = inspector.data_quality_check('sales')
for col in dq:
    print(f"{col['column_name']}: {col['null_pct']}% nulls, {col['distinct_count']} distinct")
```

## why not just use pandas + snowflake connector?

you can, but then you're writing the same connection boilerplate, retry logic, and staging dance every time. this handles it once so i can focus on the actual queries.
