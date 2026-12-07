import logging
import sqlite3
import time
import csv

# ==================================================================
# SETUP - CREATE LOGGER, CSV, AND ESTABLISH DATABASE CONNECTION
# ==================================================================
db = sqlite3.connect("voter_turnout.db")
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
csv_writer = csv.writer(results_file) # use writer to add data to file
csv_writer.writerow(["Query Name", "Index", "Test ID", "Execution Time (ms)"]) # Column headers that will be used for all queries

# ==================================================================
# TEST QUERIES
# ==================================================================
select_all = """
                SELECT * FROM voter_turnout
            """
select_election_turnout = """
                        SELECT turnout, election 
                        FROM voter_turnout 
                        WHERE year BETWEEN 2020 AND 2024
                    """
select_one_election = """
                    SELECT turnout 
                    FROM voter_turnout 
                    WHERE geo_unit=20 AND election="2024 Presidential Primary"
                """
delete_one_record = """
                DELETE FROM voter_turnout WHERE geo_unit=20 AND election="2024 Presidential Primary"
            """
delete_range_records = """
                    DELETE FROM voter_turnout WHERE year BETWEEN 2020 AND 2024
                """

# ==================================================================
# APPLY INDEXES TO DATABASE
# ==================================================================

# ==================================================================
# TEST QUERIES 
# ==================================================================
def execute_query(query_name, applied_index, query):
    """ 
        query_name (string) -> name of the query being executed, used to identify the query that will be executed
        applied_index (string) -> name of indexing strategy being applied to the query. Acceptable values include:
                                    "hash", "b-tree", or "none" which indicates that no indexing strategy was applied
        query (SQL query) -> query that will be executed for testing purposes

        Given a query "query", execute it 5 times for data testing.
        Log query start time, end time, and execution time.
        Also log the query being executed and the applied indexing strategy
    """
    # Log query being used along with the indexing strategy that's applied 
    log.info("=== BEGINNING %s EXECUTION TEST WITH %s INDEX STRATEGY ===== ", query_name, applied_index)

    # Execute given query 5 times, log output for each test
    try:
        for test_id in range(1,6):
            log.info("=== BEGINNING TEST: %s ===== ", test_id)
            start = time.perf_counter() # Start timer

            res = curr.execute(query) # Execute query
            db.commit()

            end = time.perf_counter() # End timer
            execution_time = end - start

            sum_rows_fetched = sum(res.fetchall()) # Count number of rows fetched

            # Calculate time difference, log execution time, and save data to CSV file
            csv_writer.writerow([query_name, applied_index, test_id, execution_time])
            log.info("TEST %s FETCHED %s ROWS IN SECONDS: %s", test_id, sum_rows_fetched, execution_time)
            log.info("=== END TEST %s ===== ", test_id)

    except:
        log.error("=== ERROR: FAILED TO EXECUTE TEST %s FOR QUERY %s ===== ", test_id, query_name)

# ==================================================================
# QUERY EXECUTION SPACE - RUN AND TIME QUERY EXECUTIONS
# ==================================================================
execute_query("select_all_records", "none", select_all)
execute_query("select_all_records", "hash", select_all)
execute_query("select_all_records", "b-tree", select_all)

execute_query("select_range", "none", select_election_turnout)
execute_query("select_range", "hash", select_election_turnout)
execute_query("select_range", "b-tree", select_election_turnout)

execute_query("select_one_election", "none", select_one_election)
execute_query("select_one_election", "hash", select_one_election)
execute_query("select_one_election", "b-tree", select_one_election)

execute_query("delete_one_record", "none", delete_one_record)
execute_query("delete_one_record", "hash", delete_one_record)
execute_query("delete_one_record", "b-tree", delete_one_record)

execute_query("delete_range_records", "none", delete_range_records)
execute_query("delete_range_records", "hash", delete_range_records)
execute_query("delete_range_records", "b-tree", delete_range_records)