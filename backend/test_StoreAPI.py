import pytest
from unittest.mock import patch
from StoreAPI import StoreAPI


# ==========================================
# FUNCTIONALITY TESTING (HAPPY PATHS)
# ==========================================

def test_get_shop_list_returns_catalog():
    """
    Test ID: ST-01
    Category: Functionality Testing (StoreAPI.getShopList)
    Tests: Retrieving the master furniture shop catalog.
    Expected Outcome: Returns success=True with all 10 defined furniture items and expected pricing.
    """
    res = StoreAPI.getShopList()

    assert res["success"] is True
    assert len(res["items"]) == 10
    assert res["items"]["plant"]["price"] == 50
    assert res["items"]["bed"]["price"] == 120


@patch("StoreAPI.users_col")
def test_buy_furniture_success(mock_users_col):
    """
    Test ID: ST-02
    Category: Functionality Testing (StoreAPI.buyFurniture)
    Tests: Purchasing 2 potted plants (50 coins each = 100 coins total) with sufficient user balance.
    Expected Outcome: Atomically deducts 100 currency, increments inventory.total_owned.plant by 2, and returns updated state.
    """
    mock_users_col.find_one_and_update.return_value = {
        "currency": 200,
        "inventory": {"total_owned": {"plant": 3}, "placed_furniture": {}},
    }

    res = StoreAPI.buyFurniture("user_123", "plant", 2)

    assert res["success"] is True
    assert res["currency"] == 200
    assert res["inventory"]["total_owned"]["plant"] == 3

    query_arg = mock_users_col.find_one_and_update.call_args[0][0]
    update_arg = mock_users_col.find_one_and_update.call_args[0][1]
    assert query_arg == {"uuid": "user_123", "currency": {"$gte": 100}}
    assert update_arg == {"$inc": {"currency": -100, "inventory.total_owned.plant": 2}}


# ==========================================
# BOUNDARY TESTING
# ==========================================

@patch("StoreAPI.users_col")
@pytest.mark.parametrize("valid_amount", [1, 99])
def test_buy_furniture_valid_amount_bounds(mock_users_col, valid_amount):
    """
    Test ID: ST-03
    Category: Boundary Testing (StoreAPI.buyFurniture)
    Tests: Exact minimum (1) and maximum (99) purchase quantity boundaries.
    Expected Outcome: Both boundary amounts pass validation and invoke atomic MongoDB update.
    """
    mock_users_col.find_one_and_update.return_value = {
        "currency": 500,
        "inventory": {"total_owned": {"pet_bowl": valid_amount}},
    }

    res = StoreAPI.buyFurniture("user_123", "pet_bowl", valid_amount)

    assert res["success"] is True
    mock_users_col.find_one_and_update.assert_called_once()


@patch("StoreAPI.users_col")
@pytest.mark.parametrize("bad_amount", [0, -1, 100, 1.5, "2", None])
def test_buy_furniture_invalid_amounts(mock_users_col, bad_amount):
    """
    Test ID: ST-04
    Category: Boundary Testing (StoreAPI.buyFurniture)
    Tests: Out-of-range and wrong-type quantities (0, negative, 100, float, string, None).
    Expected Outcome: Fails fast with 'Amount must be between 1 and 99.' without hitting MongoDB.
    """
    res = StoreAPI.buyFurniture("user_123", "plant", bad_amount)

    assert res["success"] is False
    assert "between 1 and 99" in res["error"].lower()
    mock_users_col.find_one_and_update.assert_not_called()


# ==========================================
# ERROR HANDLING TESTING
# ==========================================

@patch("StoreAPI.users_col")
def test_buy_furniture_invalid_item_id(mock_users_col):
    """
    Test ID: ST-05
    Category: Error Handling Testing (StoreAPI.buyFurniture)
    Tests: Attempting to purchase a furniture_id that does not exist in masterShopDict.
    Expected Outcome: Fails fast with 'Furniture not found.' before querying MongoDB.
    """
    res = StoreAPI.buyFurniture("user_123", "golden_throne", 1)

    assert res["success"] is False
    assert "furniture not found" in res["error"].lower()
    mock_users_col.find_one_and_update.assert_not_called()


@patch("StoreAPI.users_col")
def test_buy_furniture_insufficient_funds(mock_users_col):
    """
    Test ID: ST-06
    Category: Error Handling Testing (StoreAPI.buyFurniture)
    Tests: Attempting to purchase an item when user exists but currency < total_cost.
    Expected Outcome: Atomic update returns None, existence check confirms user exists, returns 'Not enough currency.'.
    """
    mock_users_col.find_one_and_update.return_value = None
    mock_users_col.find_one.return_value = {"_id": "existing_user_id"}

    res = StoreAPI.buyFurniture("user_123", "bed", 1)

    assert res["success"] is False
    assert "not enough currency" in res["error"].lower()


@patch("StoreAPI.users_col")
def test_buy_furniture_user_not_found(mock_users_col):
    """
    Test ID: ST-07
    Category: Error Handling Testing (StoreAPI.buyFurniture)
    Tests: Attempting to purchase furniture for a nonexistent UUID.
    Expected Outcome: Returns success=False with 'User not found.'.
    """
    mock_users_col.find_one_and_update.return_value = None
    mock_users_col.find_one.return_value = None

    res = StoreAPI.buyFurniture("ghost_user", "plant", 1)

    assert res["success"] is False
    assert "user not found" in res["error"].lower()