import uuid

from database import users_col
from pymongo import ReturnDocument
from pymongo.errors import PyMongoError
import re
class RoomAPI:
    
    GRID_MIN = 1
    GRID_MAX = 6

    FOOD_COST = 70
    FOOD_HUNGER_INCREASE = 10
    MAX_HUNGER = 100

    @staticmethod
    def validateNewLayout(uuid, editData):
        # 1. Fail-Fast Payload & Bounds Check
        if not isinstance(editData, dict):
            return {"success": False, "error": "Invalid payload: editData must be a dictionary."}

        removed_data = editData.get("removed", {})
        placed_data = editData.get("placed", {})

        if not isinstance(removed_data, dict) or not isinstance(placed_data, dict):
            return {"success": False, "error": "Invalid payload: 'placed' and 'removed' must be dictionaries."}

        for action_name, section in (("removed", removed_data), ("placed", placed_data)):
            for item_id, placements in section.items():
                if not isinstance(item_id, str) or not isinstance(placements, list):
                    return {"success": False, "error": f"Invalid format in '{action_name}' for item '{item_id}'."}

                for pos in placements:
                    if not isinstance(pos, dict) or "x" not in pos or "y" not in pos:
                        return {"success": False, "error": f"Missing coordinates in '{action_name}' for '{item_id}'."}

                    x, y = pos["x"], pos["y"]
                    # Use `type(...) is int` so Python booleans (True/False) don't sneak through as 1/0
                    if type(x) is not int or type(y) is not int:
                        return {"success": False, "error": f"Coordinates must be integers for '{item_id}'."}

                    if not (RoomAPI.GRID_MIN <= x <= RoomAPI.GRID_MAX and RoomAPI.GRID_MIN <= y <= RoomAPI.GRID_MAX):
                        return {"success": False, "error": f"Coordinates ({x}, {y}) out of bounds."}
                    
        # 2. Fetch live user data from MongoDB
        user_data = users_col.find_one(
            {"uuid": uuid},
            {"inventory": 1, "_id": 0}
        )

        if not user_data or "inventory" not in user_data:
            return {"success": False, "error": "User or inventory not found."}

        inventory_data = user_data["inventory"]
        placed_furniture = inventory_data.get("placed_furniture", {})
        total_owned = inventory_data.get("total_owned", {})

        # 3. Apply Removals to the local board
        for item_id, placements in removed_data.items():
            if item_id not in placed_furniture:
                return {"success": False, "error": f"Invalid removal: '{item_id}' is not on the board."}

            for pos in placements:
                target = {"x": pos["x"], "y": pos["y"]}
                
                # Blocks phantom removals AND duplicate removals in the same payload
                if target not in placed_furniture[item_id]:
                    return {"success": False, "error": f"Invalid removal: '{item_id}' not found at ({pos['x']}, {pos['y']})."}
                
                placed_furniture[item_id].remove(target)

            # Clean up empty arrays so MongoDB stays tidy
            if not placed_furniture[item_id]:
                del placed_furniture[item_id]
                
        # 4. Build occupied_tiles set from the post-removal board
        occupied_tiles = set()
        for placements in placed_furniture.values():
            for pos in placements:
                occupied_tiles.add((pos["x"], pos["y"]))

        # 5. Apply New Placements & Check Collisions
        for item_id, placements in placed_data.items():
            if item_id not in placed_furniture:
                placed_furniture[item_id] = []

            for pos in placements:
                coord = (pos["x"], pos["y"])

                if coord in occupied_tiles:
                    return {"success": False, "error": f"Tile collision at ({pos['x']}, {pos['y']}) for '{item_id}'."}

                occupied_tiles.add(coord)
                placed_furniture[item_id].append({"x": pos["x"], "y": pos["y"]})

        # 6. Final Inventory Check against total_owned
        for item_id, placements in placed_furniture.items():
            owned_count = total_owned.get(item_id, 0)
            if len(placements) > owned_count:
                return {
                    "success": False,
                    "error": f"Not enough '{item_id}' in inventory (placed {len(placements)}, owned {owned_count})."
                }

        # 7. Save updated layout to MongoDB
        users_col.update_one(
            {"uuid": uuid},
            {"$set": {"inventory.placed_furniture": placed_furniture}}
        )

        return {"success": True, "placed_furniture": placed_furniture}
    
    
    # Visit a friend's room by room code
    @staticmethod
    def visitRoom(room_code: str):
        normalized = room_code.strip().upper()
        if not re.fullmatch(r"[A-Z0-9-]{4,12}", normalized):
            return {"success": False, "error": "Invalid room code format."}

        friend = users_col.find_one(
            {"room_code": normalized},
            {
                "_id": 0,
                "username": 1,
                "room_code": 1,
                "inventory.placed_furniture": 1,
                "pet": 1,
            },
        )

        if not friend:
            return {"success": False, "error": "Room not found."}

        return {
            "success": True,
            "room": {
                "username": friend.get("username", "Friend"),
                "room_code": friend.get("room_code", normalized),
                "placed_furniture": friend.get("inventory", {}).get("placed_furniture", {}),
                "pet": friend.get("pet", {}),
            },
        }

    # purchase food and feed user's pet
    @staticmethod
    def feedPet(amount_purchased: int, uui: str):

        # 1. validate purchase amount
        if type(amount_purchased) is not int or amount_purchased < 1:
            return {
                "success": False,
                "error": "Amount purchased must be a positive integer."
            }

        # 2. validate the user uuid
        if not isinstance(uuid, str) or not uuid.strip():
            return {
                "success": False,
                "error": "Invalid user UUID."
            }

        # 3. calculate total cost and hunger increase
        total_cost = amount_purchased * RoomAPI.FOOD_COST
        hunger_increase = (
            amount_purchased * RoomAPI.FOOD_HUNGER_INCREASE
        )

        # preven values from exceeding mongoDB's integer range
        if total_cost > 2**63 - 1:
            return {
                "success": False,
                "error": "Purchase amount is too large."
            }

        try:
            # 4. check affordability and update user data
            updated_user = users_col.find_one_and_update(
                {
                    "uuid": uuid,
                    "currency": {"$gte": total_cost},
                    "pet.currentHunger": {"$type": "number"}
                },
                [
                    {
                        "$set": {
                            "currency": {
                                "$subtract": [
                                    "$currency",
                                    total_cost
                                ]
                            },
                            "pet.currentHunger": {
                                "$min": [
                                    RoomAPI.MAX_HUNGER,
                                    {
                                        "$add": [
                                            "$pet.currentHunger",
                                            hunger_increase
                                        ]
                                    }
                                ]
                            }
                        }
                    }
                ],
                projection={
                    "_id": 0,
                    "currency": 1,
                    "pet.currentHunger": 1
                },
                return_document=ReturnDocument.AFTER
            )

            # 5. handle unsuccessful purchases
            if updated_user is None:
                user_data = users_col.find_one(
                    {"uuid": uuid},
                    {
                        "_id": 0,
                        "currency": 1,
                        "pet.currentHunger": 1
                    }
                )

                if user_data is None:
                    return {
                        "success": False,
                        "error": "User not found."
                    }

                if user_data.get("currency", 0) < total_cost:
                    return {
                        "success": False,
                        "error": "Insufficient funds."
                    }

                return {
                    "success": False,
                    "error": "Insufficient funds."
                }

            # 6. return updated values to front end
            return {
                "success": True,
                "currency": updated_user["currency"],
                "currentHunger": updated_user["pet"]["currentHunger"]
            }

        except PyMongoError:
            return {
                "success": False,
                "error": "Database error while feeding pet."
            }
