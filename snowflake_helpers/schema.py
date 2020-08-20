"""
schema inspection and comparison utilities
"""


class SchemaInspector:
    """inspect and compare snowflake schemas"""

    def __init__(self, connection):
        self.conn = connection

    def get_columns(self, table_name, schema=None):
        """get column info for a table"""
        sql = """
        SELECT
            column_name,
            data_type,
            is_nullable,
            character_maximum_length,
            numeric_precision,
            column_default
        FROM information_schema.columns
        WHERE table_name = UPPER(%(table)s)
        """
        params = {'table': table_name}
        if schema:
            sql += " AND table_schema = UPPER(%(schema)s)"
            params['schema'] = schema

        sql += " ORDER BY ordinal_position"
        return self.conn.execute(sql, params)

    def compare_schemas(self, table_a, table_b):
        """
        compare two tables' schemas. returns added, removed, and changed columns.
        useful for catching schema drift between environments.
        """
        cols_a = {c['column_name']: c for c in self.get_columns(table_a)}
        cols_b = {c['column_name']: c for c in self.get_columns(table_b)}

        added = set(cols_b.keys()) - set(cols_a.keys())
        removed = set(cols_a.keys()) - set(cols_b.keys())
        common = set(cols_a.keys()) & set(cols_b.keys())

        changed = {}
        for col in common:
            if cols_a[col]['data_type'] != cols_b[col]['data_type']:
                changed[col] = {
                    'from': cols_a[col]['data_type'],
                    'to': cols_b[col]['data_type'],
                }

        return {
            'added': list(added),
            'removed': list(removed),
            'type_changed': changed,
            'match': len(added) == 0 and len(removed) == 0 and len(changed) == 0,
        }

    def data_quality_check(self, table_name, columns=None):
        """
        quick data quality report — null rates, distinct counts, min/max
        """
        all_cols = self.get_columns(table_name)
        check_cols = columns or [c['column_name'] for c in all_cols]

        results = []
        for col in check_cols:
            sql = f"""
            SELECT
                '{col}' as column_name,
                COUNT(*) as total_rows,
                COUNT("{col}") as non_null,
                COUNT(*) - COUNT("{col}") as null_count,
                ROUND((COUNT(*) - COUNT("{col}")) * 100.0 / COUNT(*), 2) as null_pct,
                COUNT(DISTINCT "{col}") as distinct_count,
                MIN("{col}") as min_val,
                MAX("{col}") as max_val
            FROM {table_name}
            """
            result = self.conn.execute(sql)
            if result:
                results.append(result[0])

        return results

    def print_schema(self, table_name):
        """pretty print table schema"""
        columns = self.get_columns(table_name)
        print(f'\n{table_name}')
        print('-' * 60)
        for col in columns:
            nullable = 'NULL' if col['is_nullable'] == 'YES' else 'NOT NULL'
            print(f"  {col['column_name']:30s}  {col['data_type']:15s}  {nullable}")
