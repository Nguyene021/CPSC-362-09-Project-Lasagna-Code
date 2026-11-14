import os

import certifi
from dotenv import load_dotenv
from pymongo import MongoClient
from pathlib import Path

# load environment variables from .env file
load_dotenv(Path(__file__).resolve().parents[1] / ".env")

MONGO_URI = os.getenv("MONGO_URI")

if not MONGO_URI:
    raise RuntimeError(
        "MONGO_URI is missing from the environment."
    )

# create mongo client
client = MongoClient(
    MONGO_URI,
    tlsCAFile=certifi.where(),
    serverSelectionTimeoutMS=5000
)

# connect to the database and collections
db = client["pawgress_db"]
users_col = db["UserData"]

# test connection to db
def check_database_connection():
    client.admin.command("ping")
    return True