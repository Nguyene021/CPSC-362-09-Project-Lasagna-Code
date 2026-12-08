from pymongo import ReturnDocument
from database import users_col

class StoreAPI:
    masterShopDict = {
        "plant": {"name": "Potted Plant", "price": 50, "sprite": "/sprites/plant.png"},
        "bed": {"name": "Pet Bed", "price": 120, "sprite": "/sprites/bed.png"},
        "rug": {"name": "Cozy Rug", "price": 80, "sprite": "/sprites/rug.png"},
        "bookshelf": {"name": "Bookshelf", "price": 100, "sprite": "/sprites/bookshelf.png"},
        "chair": {"name": "Wooden Chair", "price": 50, "sprite": "/sprites/chair.png"},
        "dresser": {"name": "Small Dresser", "price": 70, "sprite": "/sprites/dresser.png"},
        "lamp": {"name": "Standing Lamp", "price": 100, "sprite": "/sprites/lamp.png"},
        "pet_bowl": {"name": "Pet Bowl", "price": 30, "sprite": "/sprites/pet_bowl.png"},
        "sofa": {"name": "Soft Sofa", "price": 80, "sprite": "/sprites/sofa.png"},
        "table": {"name": "Wooden Table", "price": 50, "sprite": "/sprites/table.png"},
    }

    @staticmethod
    def getShopList():
        return {"success": True, "items": StoreAPI.masterShopDict}

    @staticmethod
    def buyFurniture(uuid: str, furniture_id: str, amount: int):
        if not isinstance(amount, int) or amount < 1 or amount > 99:
            return {"success": False, "error": "Amount must be between 1 and 99."}

        if furniture_id not in StoreAPI.masterShopDict:
            return {"success": False, "error": "Furniture not found."}

        total_cost = StoreAPI.masterShopDict[furniture_id]["price"] * amount

        updated_user = users_col.find_one_and_update(
            {"uuid": uuid, "currency": {"$gte": total_cost}},
            {
                "$inc": {
                    "currency": -total_cost,
                    f"inventory.total_owned.{furniture_id}": amount,
                }
            },
            projection={"_id": 0, "currency": 1, "inventory": 1},
            return_document=ReturnDocument.AFTER,
        )

        if not updated_user:
            exists = users_col.find_one({"uuid": uuid}, {"_id": 1})
            if not exists:
                return {"success": False, "error": "User not found."}
            return {"success": False, "error": "Not enough currency."}

        return {
            "success": True,
            "currency": updated_user.get("currency", 0),
            "inventory": updated_user.get("inventory", {}),
        }
