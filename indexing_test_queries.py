import logging
import psycopg2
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

# CONVERT CSV TO SQL FOR EACH INDEX ================================
# Create voter turnout table 
curr.execute(
    """
        CREATE TABLE IF NOT EXISTS voter_turnout(
            geo_level VARCHAR(255),
            geo_unit INT,
            voted INT,
            did_not_vote INT,
            not_eligible_to_vote INT,
            turnout REAL,
            election VARCHAR(255),
            election_date DATE,
            election_year INT
        );
    """
)

# Convert data file from csv to SQL table
with open("Historical_Voter_Turnout.csv") as voter_turnout:
    voter_data = csv.reader(voter_turnout, delimiter=",")

    for row in voter_data:
        # Add data in row to tuple to add to sql dataset piece of data 
        data = (row[0],row[1],row[2],row[3],row[4],row[5],row[6],row[7],row[8],)

        curr.execute(
            """
                INSERT INTO voter_turnout(geo_level,
                            geo_unit,
                            voted,
                            did_not_vote,
                            not_eligible_to_vote,
                            turnout,
                            election,
                            election_date,
                            election_year)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            data
        )
        db.commit()

# ==================================================================
# TEST QUERIES
# ==================================================================
select_all = """
                SELECT * FROM voter_turnout WHERE election_year=2024
            """
select_election_turnout = """
                        SELECT turnout, election 
                        FROM voter_turnout 
                        WHERE election_year BETWEEN 2020 AND 2024
                    """
select_one_election = """
                    SELECT turnout 
                    FROM voter_turnout 
                    WHERE geo_unit=20 AND election="2024 Presidential Primary"
                """

def execute_query(query_name, applied_index, query):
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
    log.info("=== BEGINNING %s EXECUTION TEST WITH %s INDEX STRATEGY ===== ", query_name, applied_index)

    # Apply selected index to table based on input parameters
    if applied_index == "hash": curr.execute("""CREATE INDEX hash_idx ON voter_turnout USING hash (turnout);""")
    elif applied_index == "btree": curr.execute("""CREATE INDEX btree_idx ON voter_turnout (geo_level) INCLUDE (turnout);""")
    curr.execute("ANALYZE voter_turnout")
    db.commit()

    # Execute given query 5 times, log output for each test
    try:
        for test_id in range(1,6):
            log.info("=== BEGINNING TEST: %s ===== ", test_id)
            start = time.perf_counter() # Start timer

            res = curr.execute(query) # Execute query
            db.commit()

            end = time.perf_counter() # End timer
            execution_time = end - start

            # Calculate time difference, log execution time, and save data to CSV file
            res_writer.writerow([query_name, applied_index, test_id, execution_time])
            log.info("TEST %s EXECUTED IN MILISECONDS: %s", test_id, execution_time)
            log.info("=== END TEST %s ===== ", test_id)

        # Drop index to prepare for next series of tests
        if applied_index != "none": curr.execute("DROP INDEX %s FROM voter_turnout", applied_index+"_idx")
        db.commit()

    except:
        log.error("=== ERROR: FAILED TO EXECUTE TEST %s FOR QUERY %s ===== ", test_id, query_name)

# ==================================================================
# QUERY EXECUTION SPACE - RUN AND LOG QUERY EXECUTIONS
# ==================================================================
execute_query("select_all_records", "none", select_all)
execute_query("select_all_records", "hash", select_all)
execute_query("select_all_records", "btree", select_all)

execute_query("select_range", "none", select_election_turnout)
execute_query("select_range", "hash", select_election_turnout)
execute_query("select_range", "btree", select_election_turnout)

execute_query("select_one_election", "none", select_one_election)
execute_query("select_one_election", "hash", select_one_election)
execute_query("select_one_election", "btree", select_one_election)

# Close database connection
curr.close()
db.close()