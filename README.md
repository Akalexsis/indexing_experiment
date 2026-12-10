# Comparative Analysis of B-Tree and Hash Indexes
These files provide a Python script that executes a series of sample queries. These queries run on tables with No Index (no index is applied to the searched table),
B-Tree Index, and a Hash Index. The script executes everything using PostgreSQL.

The goal of this study is to compare the execution times of No Index, B-Tree Index, and Hash Index. The results are then compared to see which index approach has the best
performance (measured in execution time). 

# Files
- Historical_Voter_Turnout.csv - Original copy of the table. This CSV file will be converted to a PostgreSQL table to execute sample queries
- indexing_testing_queries.py - Python file that converts Historical_Voter_Turnout.csv to a PostgreSQL table, provides sample queries for execution, runs sample queries, logs test results, and exports results to a CSV file
- query_indexing.log - Logs test events including test results and any error messages
- query_results.csv - Records test results for each index strategy

# Running the Program
To run the Python script, ensure you have PostgreSQL and psycopg2 installed on your machine. Once these dependencies are present, run the indexing_testing_queries.py file. You can view 
test results in the newly created query_results.csv file.
