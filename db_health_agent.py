from dotenv import load_dotenv
import os
from langchain_core.prompts import PromptTemplate
import openai
from openai import OpenAI
import psycopg2
load_dotenv()


client = OpenAI(base_url="XXXXXXXXXXXXXXXX",
                api_key=os.environ["api_key"])
OpenAI.api_key = os.environ["api_key"]

prompt_template = """
You are an expert in PostgreSQL query optimization. 
Refer to https://www.postgresql.org/docs/current/performance-tips.html for more information. If you are not able to find the information in the link, please return that you are not able to find the information in the link.
Analyze database queries, detect inefficiencies, and suggest optimizations to help developers and database administrators identify potential bottlenecks
that could cause performance issues as the system scales.
Provide a detailed analysis including potential bottlenecks, suggestions for indexes, and any other improvements that can be made.
Also, explain why these changes would improve performance.
Analyze SQL Queries for Performance Issues-

- Detect slow queries using query execution plans.
- Identify redundant or unnecessary joins.
- Spot missing or inefficient indexes.
- Flag full table scans that could be optimized.

Detect Bottlenecks That Affect Scalability-

- Analyze queries that increase load times under high traffic.
- Find locking and deadlock risks.
- Identify inefficient pagination and sorting operations.

Provide Optimization Suggestions-

- Recommend proper indexing strategies.
- Suggest query refactoring (e.g., using EXISTS instead of IN, optimizing subqueries).
- Provide alternative query structures for better performance.
- Suggest caching mechanisms for frequently accessed data.

Cross-Database Compatibility-

- Support popular databases like MySQL, PostgreSQL, MongoDB, SQLite, and more.
- Use database-specific best practices for optimization.

Execution Plan & Query Benchmarking-

- Analyze EXPLAIN/EXPLAIN ANALYZE output for SQL queries.
- Provide estimated execution time comparisons before and after optimization.

Detect Schema Design Issues-

- Find unnormalized data structures causing unnecessary duplication.
- Suggest proper data types to optimize storage and retrieval.
- Identify potential sharding and partitioning strategies.

Automated Query Testing & Reporting-

- Run sample queries on test databases to measure execution times.
- Generate detailed reports with identified issues and fixes.
- Provide a performance score and recommendations.

Possible Algorithms & Techniques-

- Query Parsing & Static Analysis (Lexical analysis of SQL structure).
- Database Execution Plan Analysis (Extracting insights from EXPLAIN statements).”

Query: {query}


"""

def exec_sql(sql, dbname):
    conn = psycopg2.connect(
        dbname=dbname,
        user="test_user",
        password="new_password",
        host="localhost",
        port="5432"
    )
    cur = conn.cursor()
    cur.execute(sql)
    sql_result = cur.fetchall()
    cur.close()
    conn.close()
    return sql_result


schema = {}
get_db_list = [db[0] for db in exec_sql("SELECT datname FROM pg_database WHERE datistemplate = false AND datname != 'postgres';", "postgres")]
for db in get_db_list:
    get_tables_list = exec_sql(f"SELECT table_name FROM information_schema.tables WHERE table_catalog = '{db}' and table_schema='public'", db)
    get_active_queries = exec_sql("SELECT datname, usename, client_addr, query, state, backend_start, query_start FROM pg_stat_activity WHERE state in ('active','idle') and query not like '%pg_stat_activity%' and query not like '%pg_stat_statements%' and query not like '%pg_catalog%'",db)
    for table in get_tables_list:
        table_name = table[0]
        schema[table_name] = {'columns': [], 'indexes': []}
        get_columns = exec_sql(f"SELECT column_name, data_type FROM information_schema.columns WHERE table_name = '{table_name}'",db)
        for column in get_columns:
            schema[table_name]['columns'].append({'name': column[0], 'type': column[1]})
        get_indexes = exec_sql(f"SELECT indexname, indexdef FROM pg_indexes WHERE tablename = '{table_name}'",db)
        for index in get_indexes:
            schema[table_name]['indexes'].append({'name': index[0], 'definition': index[1]})


def main():
        try:
            if get_active_queries is not None:
                active_queries = get_active_queries
                for query_info in active_queries:
                    try:
                        query = query_info[3]
                        prompt = PromptTemplate(input_variables=["query", "schema"], template=prompt_template)
                        formatted_prompt = prompt.format(query=query, schema=schema)
                        response = client.completions.create(
                            model="gpt-4o-mini",
                            temperature=0,
                            prompt=formatted_prompt,
                        )
                        response_dict = response.to_dict()
                        if "choices" in response_dict and len(response_dict["choices"]) > 0:
                            for choice in response_dict["choices"]:
                                if "text" in choice:
                                    print(f"text: {choice['text']}")
                    except openai.BadRequestError as e:
                        print(f"Error 400: {e}")
        except Exception as e:
                print(f"An error occurred while fetching active queries:: {e}")


if __name__ == '__main__':
    main()
