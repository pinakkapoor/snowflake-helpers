"""
query helpers — templated queries, dry runs, result formatting
"""

import csv
import io
from jinja2 import Template


class QueryRunner:
    """run templated queries and format results"""

    def __init__(self, connection):
        self.conn = connection

    def render_template(self, template_str, **kwargs):
        """render a jinja2 template string with parameters"""
        tmpl = Template(template_str)
        return tmpl.render(**kwargs)

    def run_template(self, template_str, **kwargs):
        """render template and execute"""
        sql = self.render_template(template_str, **kwargs)
        return self.conn.execute(sql)

    def dry_run(self, sql):
        """
        explain the query without executing
        useful for checking if a query will work before running it
        """
        explain_sql = f"EXPLAIN {sql}"
        try:
            return self.conn.execute(explain_sql)
        except Exception as e:
            return {'error': str(e)}

    def to_csv(self, results, output_file=None):
        """convert query results to csv"""
        if not results:
            return ''

        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(results)

        csv_str = output.getvalue()
        if output_file:
            with open(output_file, 'w') as f:
                f.write(csv_str)
        return csv_str

    def row_count(self, table):
        """quick row count for a table"""
        results = self.conn.execute(f"SELECT COUNT(*) as cnt FROM {table}")
        return results[0]['cnt'] if results else 0

    def sample(self, table, n=10):
        """get n random rows from a table"""
        return self.conn.execute(f"SELECT * FROM {table} SAMPLE ({n} ROWS)")

    def table_exists(self, table_name, schema=None):
        """check if a table exists"""
        sql = """
        SELECT COUNT(*) as cnt
        FROM information_schema.tables
        WHERE table_name = UPPER(%(table)s)
        """
        params = {'table': table_name}
        if schema:
            sql += " AND table_schema = UPPER(%(schema)s)"
            params['schema'] = schema

        results = self.conn.execute(sql, params)
        return results[0]['cnt'] > 0 if results else False
