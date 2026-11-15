from database import users_col

class RoomAPI:
    # def FetchRoomData(uuid):
    #     user = users_col.find_one({"uuid": uuid})
    #     if user:
    #         return user.Inventory.placed_furniture
    #     print("Error: Couldn't Find Room.")
    #     return False
    
    # def fetchFriendRoom(room_code):
    #     user = users_col.find_one({"room_code": room_code})
    #     if user:
    #         return user.Inventory.placed_furniture
    #     print("Error: Couldn't Find Friend Room.")
    #     return False
    
    def validateNewLayout(uuid, editData):
        # fetch live user data from mongodb
        user_data = users_col.find_one(
        {"uuid": uuid}, 
        {"inventory": 1, "_id": 0}
        )

        if not user_data or "inventory" not in user_data:
            return {"success": False, "error": "User or inventory not found"}

        inventory_data = user_data["inventory"]
        placed_furniture = inventory_data.get("placed_furniture", {})
        total_owned = inventory_data.get("total_owned", {})

        available_inventory = total_owned.copy()

        # Deduct what is ALREADY on the board
        for item_id, placements in placed_furniture.items():
            available_inventory[item_id] = available_inventory.get(item_id, 0) - len(placements)
        
        # Add back the REMOVALS (refund the account)
        for item in editData.get("removed", []):
            item_id = item["item_id"]
            available_inventory[item_id] = available_inventory.get(item_id, 0) + 1
            
            # Discrepancy check: Trying to remove an item they didn't have on the board
            if available_inventory[item_id] > total_owned.get(item_id, 0):
                return {"success": False, "error": f"Invalid removal: '{item_id}' exceeds total owned."}
        
        # Deduct the NEW PLACEMENTS
        for item in editData.get("placed", []):
            item_id = item["item_id"]
            available_inventory[item_id] = available_inventory.get(item_id, 0) - 1
            
            # Negative check: Trying to place more than they own
            if available_inventory[item_id] < 0:
                return {"success": False, "error": f"Security violation: Not enough '{item_id}' in inventory."}

            
        
        