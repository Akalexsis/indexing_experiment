import logging
import psycopg2
from psycopg2 import sql
import time
import csv

# ==================================================================
# SETUP - CREATE LOGGER, CSV, AND ESTABLISH DATABASE CONNECTION
# ==================================================================
db = psycopg2.connect(dbname="postgres")
curr = db.cursor()

# Create experiment log to document events
log = logging.getLogger("query_indexing_log")
logging.basicConfig(
                    filename="query_indexing.log", 
                    level=logging.DEBUG,
                    format='%(asctime)s %(levelname)s: %(message)s'
                )

# Create CSV file to store experiment results
results_file = open("query_results.csv", "a")
res_writer = csv.writer(results_file) # use writer to add data to file
res_writer.writerow(["Query Name", "Index", "Test ID", "Execution Time (ms)"]) # Column headers that will be used for all queries

# ==================================================================
# CONVERT CSV TO SQL FOR EACH INDEX METHOD
# ==================================================================
# Convert data file from csv to SQL table
def csv_to_sql(table):

    with open("Historical_Voter_Turnout.csv") as voter_turnout:
        voter_data = csv.reader(voter_turnout, delimiter=",")
        
        # Create table that matches selected index
        curr.execute(
            sql.SQL("""
                CREATE TABLE IF NOT EXISTS {}(
                    geo_level VARCHAR(255),
                    geo_unit INT,
                    voted INT,
                    did_not_vote INT,
                    not_eligible_to_vote INT,
                    turnout REAL,
                    election VARCHAR(255),
                    election_date DATE,
                    election_year INT
                )""").format(sql.Identifier(table)))
        db.commit()

        # Insert each CSV row into selected table
        for row in voter_data:
            # Add data in row to tuple to add to sql dataset piece of data 
            # data = (row[0],row[1],row[2],row[3],row[4],row[5],row[6],row[7],row[8],)

            curr.execute(
                sql.SQL("""
                        INSERT INTO {}(geo_level,
                                    geo_unit,
                                    voted,
                                    did_not_vote,
                                    not_eligible_to_vote,
                                    turnout,
                                    election,
                                    election_date,
                                    election_year)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """).format(sql.Identifier(table)), row)
            db.commit()

csv_to_sql("voter_turnout")
csv_to_sql("hash_voter_turnout")
csv_to_sql("btree_voter_turnout")

# Apply indexes to appropriate table
curr.execute("""CREATE INDEX hash_idx ON hash_voter_turnout USING hash (turnout);""")
db.commit()

curr.execute("""CREATE INDEX btree_idx ON btree_voter_turnout (geo_level) INCLUDE (turnout);""")
db.commit()

log.info("=== SUCCESSFULLY CREATED ALL TABLES ===")
# ==================================================================
# TEST QUERIES
# ==================================================================
# Sample queries to execute
select_2024_turnout = """
                SELECT turnout FROM {} WHERE election_year=2024
            """
select_election_turnout = """
                        SELECT turnout, election 
                        FROM {} 
                        WHERE turnout >= 0.05
                    """
select_geo_turnout = """
                    SELECT * 
                    FROM {} 
                    WHERE geo_level='Council District' AND turnout >= 0.05
                """

def execute_query(table, query_name, applied_index, query):
    """ 
        query_name (string) -> identifies the query that will be executed
        applied_index (string) -> name of indexing strategy being applied to the query. 
                                Acceptable values include: "hash", "b-tree", or "none" 
                                which indicates that no indexing strategy was applied
        query (SQL query) -> query that will be executed for testing purposes

        Given a query "query", execute it 5 times for data testing.
        Log query start time, end time, and execution time.
        Also log the query being executed and the applied indexing strategy
    """
    # Log query being used along with the indexing strategy that's applied 
    log.info("=== BEGINNING %s EXECUTION USING %s INDEX ===== ", query_name, applied_index)

    # Execute given query 5 times, log output for each test
    try:
        for test_id in range(1,6):
            log.info("=== BEGINNING TEST: %s ===== ", test_id)
            start = time.perf_counter() # Start timer

            res = curr.execute(sql.SQL(query).format(sql.Identifier(table))) # Execute query
            db.commit()

            end = time.perf_counter() # End timer
            execution_time = end - start

            # Calculate time difference, log execution time, and save data to CSV file
            res_writer.writerow([query_name, applied_index, test_id, execution_time])
            log.info("TEST %s EXECUTED IN MILISECONDS: %s", test_id, execution_time)
            log.info("=== END TEST %s ===== ", test_id)

    except:
        log.error("=== ERROR: FAILED TO EXECUTE TEST %s FOR QUERY %s ===== ", test_id, query_name)

# ==================================================================
# QUERY EXECUTION SPACE - RUN AND LOG QUERY EXECUTIONS
# ==================================================================
# Queries without any index applied
execute_query("voter_turnout", "select_2024_turnout", "none", select_2024_turnout)
execute_query("voter_turnout", "select_range", "none", select_election_turnout)
execute_query("voter_turnout", "select_geo_turnout", "none", select_geo_turnout)
log.info(" == ALL QUERIES WITH NO INDEX COMPLETED ==")

# Apply hash index, execute queries, then drop index once done
execute_query("hash_voter_turnout", "select_2024_turnout", "hash", select_2024_turnout)
execute_query("hash_voter_turnout", "select_range", "hash", select_election_turnout)
execute_query("hash_voter_turnout", "select_geo_turnout", "hash", select_geo_turnout)
log.info(" == ALL QUERIES WITH HASH INDEX COMPLETED ==")

# Apply btree index, execute queries, then drop index once done
execute_query("btree_voter_turnout", "select_2024_turnout", "btree", select_2024_turnout)
execute_query("btree_voter_turnout", "select_range", "btree", select_election_turnout)
execute_query("btree_voter_turnout", "select_geo_turnout", "btree", select_geo_turnout)
log.info(" == ALL QUERIES WITH BTREE INDEX COMPLETED ==")

# Close database connection
curr.close()
db.close()