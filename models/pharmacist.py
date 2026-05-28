from database.connection import execute_query, execute_query_one

def get_pharmacist_by_name(name: str) -> dict:
    return execute_query_one(
        "SELECT * FROM PHARMACIST WHERE name = :n",
        {"n": name}
    )
