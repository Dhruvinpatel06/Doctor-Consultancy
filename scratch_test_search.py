import sys
import os

project_dir = r"d:\Semester-4\DBMS-Lab\project\final"
sys.path.insert(0, project_dir)
os.chdir(project_dir)

from app import create_app
app = create_app()
client = app.test_client()

with client.session_transaction() as sess:
    sess["user_id"] = "REC001"
    sess["role"] = "receptionist"

response = client.get("/api/search?q=PAT")
print(f"Status Code: {response.status_code}")
print(f"Response: {response.get_json()}")
