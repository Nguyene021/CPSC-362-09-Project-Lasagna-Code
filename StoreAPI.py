import os
import certifi
from dotenv import load_dotenv
from pymongo import MongoClient
from Inventory import Inventory

# 1. Load your secret connection string from .env
load_dotenv()
MONGO_URI = os.getenv("MONGO_URI")

# 2. Connect to PawgressCluster
client = MongoClient(MONGO_URI, tlsCAFile=certifi.where())
client.admin.command('ping')
print(":white_check_mark: Connected to PawgressCluster!")

# 3. Create 'pawgress_db' and the 'UserData' collection
db = client["pawgress_db"]
users_col = db["UserData"]

class RoomAPI:
    masterShopDict = {"furnitureID", "Amount"}

    def validatePurchase(uuid, furnitureID, amount):
        if amount < 1:
            print("Sold Out!")
            return False
        user = users_col.find_one({"uuid": uuid})
        if not user:
            print("Error: Couldn't Find User.")
            return False
        if furnitureID not in self.masterShopDict:
            return False
        return True