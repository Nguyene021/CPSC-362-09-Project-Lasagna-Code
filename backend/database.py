import os

import certifi
from dotenv import load_dotenv
from pymongo import MongoClient
from pathlib import Path

# load environment variables from .env file
load_dotenv(Path(__file__).resolve().parent / ".env")

MONGO_URL = os.getenv("MONGO_URL")

if not MONGO_URL:
    raise RuntimeError(
        "MONGO_URL is missing from the environment."
    )

# create mongo client
client = MongoClient(
    MONGO_URL,
    tlsCAFile=certifi.where(),
    serverSelectionTimeoutMS=5000
)

# connect to the database and collections
db = client["pawgress_db"]
users_col = db["UserData"]
users_col.create_index("room_code", unique=True, sparse=True)

# test connection to db
def check_database_connection():
    client.admin.command("ping")
    return True