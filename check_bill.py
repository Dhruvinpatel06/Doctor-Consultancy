import sys
sys.path.append('.')
from database.connection import execute_query
print(execute_query("SELECT column_name FROM user_tab_columns WHERE table_name = 'BILL'"))
