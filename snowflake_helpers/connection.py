"""
connection wrapper with sane defaults and retry logic
"""

import os
import time
import snowflake.connector
from contextlib import contextmanager


class SnowflakeConnection:
    """
    wraps snowflake-connector-python with:
    - env var based config (no hardcoded creds)
    - auto-retry on transient errors
    - context manager support
    """

    def __init__(self, account=None, user=None, password=None,
                 warehouse=None, database=None, schema=None, role=None):
        self.config = {
            'account': account or os.environ['SNOWFLAKE_ACCOUNT'],
            'user': user or os.environ['SNOWFLAKE_USER'],
            'password': password or os.environ['SNOWFLAKE_PASSWORD'],
            'warehouse': warehouse or os.environ.get('SNOWFLAKE_WAREHOUSE', 'COMPUTE_WH'),
            'database': database or os.environ.get('SNOWFLAKE_DATABASE'),
            'schema': schema or os.environ.get('SNOWFLAKE_SCHEMA', 'PUBLIC'),
            'role': role or os.environ.get('SNOWFLAKE_ROLE'),
        }
        # remove None values
        self.config = {k: v for k, v in self.config.items() if v is not None}
        self._conn = None

    def connect(self):
        if self._conn is None or self._conn.is_closed():
            self._conn = snowflake.connector.connect(**self.config)
        return self._conn

    def close(self):
        if self._conn and not self._conn.is_closed():
            self._conn.close()

    @contextmanager
    def cursor(self):
        conn = self.connect()
        cur = conn.cursor()
        try:
            yield cur
        finally:
            cur.close()

    def execute(self, sql, params=None, retries=3):
        """execute a query with retry on transient failures"""
        for attempt in range(retries):
            try:
                with self.cursor() as cur:
                    cur.execute(sql, params)
                    if cur.description:
                        columns = [col[0].lower() for col in cur.description]
                        return [dict(zip(columns, row)) for row in cur.fetchall()]
                    return []
            except snowflake.connector.errors.OperationalError as e:
                if attempt < retries - 1:
                    wait = 2 ** attempt
                    print(f'query failed, retrying in {wait}s: {e}')
                    time.sleep(wait)
                else:
                    raise

    def execute_many(self, statements):
        """run multiple statements in sequence"""
        results = []
        for sql in statements:
            results.append(self.execute(sql))
        return results

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, *args):
        self.close()
