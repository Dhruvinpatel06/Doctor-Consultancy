from database.connection import execute_query, execute_query_one

def get_receptionist_by_name(name: str) -> dict:
    return execute_query_one(
        "SELECT * FROM RECEPTIONIST WHERE name = :n",
        {"n": name}
    )
