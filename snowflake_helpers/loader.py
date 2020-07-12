"""
bulk data loading utilities for snowflake
handles the annoying stage → copy pattern
"""

import os
import tempfile
import pandas as pd


class BulkLoader:
    """load dataframes or csv files into snowflake tables"""

    def __init__(self, connection):
        self.conn = connection

    def load_dataframe(self, df, table_name, database=None, schema=None,
                       if_exists='append', chunk_size=10000):
        """
        load a pandas dataframe into snowflake.
        way faster than row-by-row inserts.

        if_exists: 'append', 'replace', 'fail'
        """
        full_table = self._full_table_name(table_name, database, schema)

        if if_exists == 'replace':
            self.conn.execute(f"DROP TABLE IF EXISTS {full_table}")

        # write to temp csv, stage it, copy into table
        with tempfile.NamedTemporaryFile(suffix='.csv', mode='w', delete=False) as f:
            df.to_csv(f, index=False, header=True)
            temp_path = f.name

        try:
            # create table if it doesn't exist
            self._create_table_from_df(df, full_table)

            # use snowflake's internal stage
            stage_name = f"@%{table_name}"
            self.conn.execute(f"PUT file://{temp_path} {stage_name} AUTO_COMPRESS=TRUE")
            self.conn.execute(f"""
                COPY INTO {full_table}
                FROM {stage_name}
                FILE_FORMAT = (TYPE=CSV SKIP_HEADER=1 FIELD_OPTIONALLY_ENCLOSED_BY='"')
                ON_ERROR = 'CONTINUE'
            """)

            # clean up stage
            self.conn.execute(f"REMOVE {stage_name}")

        finally:
            os.unlink(temp_path)

        print(f'loaded {len(df)} rows into {full_table}')

    def load_csv(self, filepath, table_name, **kwargs):
        """convenience: load a csv file directly"""
        df = pd.read_csv(filepath)
        self.load_dataframe(df, table_name, **kwargs)

    def _create_table_from_df(self, df, table_name):
        """infer schema from dataframe and create table"""
        type_map = {
            'int64': 'INTEGER',
            'float64': 'FLOAT',
            'object': 'VARCHAR',
            'bool': 'BOOLEAN',
            'datetime64[ns]': 'TIMESTAMP',
        }

        columns = []
        for col in df.columns:
            sf_type = type_map.get(str(df[col].dtype), 'VARCHAR')
            clean_col = col.upper().replace(' ', '_')
            columns.append(f'"{clean_col}" {sf_type}')

        col_str = ', '.join(columns)
        self.conn.execute(f"CREATE TABLE IF NOT EXISTS {table_name} ({col_str})")

    def _full_table_name(self, table, database=None, schema=None):
        parts = []
        if database:
            parts.append(database)
        if schema:
            parts.append(schema)
        parts.append(table)
        return '.'.join(parts)
