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
    def FetchRoomData(uuid):
        user = users_col.find_one({"uuid": uuid})
        if user:
            return user.Inventory.placed_furniture
        print("Error: Couldn't Find Room.")
        return False
    
    def fetchFriendRoom(room_code):
        user = users_col.find_one({"room_code": room_code})
        if user:
            return user.Inventory.placed_furniture
        print("Error: Couldn't Find Friend Room.")
        return False
    
    def validateNewLayout(uuid, newlyPlaced):
        user = users_col.find_one({"uuid": uuid})
        if user:
            coord = users_col.find_one({"placed_furniture.Coordinate": newlyPlaced})
            if coord:
                return False
            return True
        print("Error: Couldn't Find User")
        return False