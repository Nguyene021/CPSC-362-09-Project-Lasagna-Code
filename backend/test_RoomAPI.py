import pytest
from unittest.mock import patch
from RoomAPI import RoomAPI


def make_mock_user():
    """Returns a fresh mock user inventory for each test."""
    return {
        "inventory": {
            "total_owned": {
                "chair": 2,
                "table": 2,
                "lamp": 2,
                "bed": 1
            },
            "placed_furniture": {
                "chair": [{"x": 1, "y": 1}, {"x": 2, "y": 2}],
                "bed": [{"x": 3, "y": 3}]
            }
        }
    }


# ==========================================
# FUNCTIONALITY TESTING (HAPPY PATHS)
# ==========================================

@patch("RoomAPI.users_col")
def test_base_remove_two_and_add_two_new_spots(mock_users_col):
    """
    Test ID: RM-01
    Category: Functionality Testing (RoomAPI.validateNewLayout)
    Tests: Removing 2 placed chairs and placing 2 different owned items onto empty tiles.
    Expected Outcome: Returns success=True, cleans up empty chair list, saves new layout, and calls MongoDB update_one once.
    """
    mock_users_col.find_one.return_value = make_mock_user()

    edit_data = {
        "removed": {
            "chair": [{"x": 1, "y": 1}, {"x": 2, "y": 2}]
        },
        "placed": {
            "table": [{"x": 4, "y": 4}],
            "lamp": [{"x": 5, "y": 5}]
        }
    }

    res = RoomAPI.validateNewLayout("user_123", edit_data)

    assert res["success"] is True
    assert "chair" not in res["placed_furniture"]
    assert res["placed_furniture"]["table"] == [{"x": 4, "y": 4}]
    assert res["placed_furniture"]["lamp"] == [{"x": 5, "y": 5}]
    assert res["placed_furniture"]["bed"] == [{"x": 3, "y": 3}]
    mock_users_col.update_one.assert_called_once()


@patch("RoomAPI.users_col")
def test_base_replace_two_items_same_spots(mock_users_col):
    """
    Test ID: RM-02
    Category: Functionality Testing (RoomAPI.validateNewLayout)
    Tests: Removing 2 items and placing 2 different items onto those exact vacated coordinates in a single batch.
    Expected Outcome: Returns success=True with the replacement items stored at (1, 1) and (2, 2).
    """
    mock_users_col.find_one.return_value = make_mock_user()

    edit_data = {
        "removed": {
            "chair": [{"x": 1, "y": 1}, {"x": 2, "y": 2}]
        },
        "placed": {
            "table": [{"x": 1, "y": 1}],
            "lamp": [{"x": 2, "y": 2}]
        }
    }

    res = RoomAPI.validateNewLayout("user_123", edit_data)

    assert res["success"] is True
    assert res["placed_furniture"]["table"] == [{"x": 1, "y": 1}]
    assert res["placed_furniture"]["lamp"] == [{"x": 2, "y": 2}]
    mock_users_col.update_one.assert_called_once()


@patch("RoomAPI.users_col")
def test_move_single_owned_item(mock_users_col):
    """
    Test ID: RM-03
    Category: Functionality Testing (RoomAPI.validateNewLayout)
    Tests: Moving an item whose total_owned quantity is exactly 1 from (3, 3) to (6, 6).
    Expected Outcome: Returns success=True without triggering an inventory shortage error.
    """
    mock_users_col.find_one.return_value = make_mock_user()

    edit_data = {
        "removed": {"bed": [{"x": 3, "y": 3}]},
        "placed": {"bed": [{"x": 6, "y": 6}]}
    }

    res = RoomAPI.validateNewLayout("user_123", edit_data)

    assert res["success"] is True
    assert res["placed_furniture"]["bed"] == [{"x": 6, "y": 6}]
    mock_users_col.update_one.assert_called_once()


# ==========================================
# BOUNDARY TESTING
# ==========================================

@patch("RoomAPI.users_col")
def test_boundary_exact_owned_limit_and_grid_corners(mock_users_col):
    """
    Test ID: RM-04
    Category: Boundary Testing (RoomAPI.validateNewLayout)
    Tests: Placing the exact maximum owned count of tables (2 of 2) on valid grid perimeter corners (1, 6) and (6, 6).
    Expected Outcome: Returns success=True and persists both corner placements to MongoDB.
    """
    mock_users_col.find_one.return_value = make_mock_user()

    edit_data = {
        "removed": {},
        "placed": {
            "table": [{"x": 1, "y": 6}, {"x": 6, "y": 6}]
        }
    }

    res = RoomAPI.validateNewLayout("user_123", edit_data)

    assert res["success"] is True
    assert res["placed_furniture"]["table"] == [{"x": 1, "y": 6}, {"x": 6, "y": 6}]
    mock_users_col.update_one.assert_called_once()


@patch("RoomAPI.users_col")
def test_bad_actor_place_more_than_owned(mock_users_col):
    """
    Test ID: RM-05
    Category: Boundary Testing (RoomAPI.validateNewLayout)
    Tests: Placing 3 tables when total_owned is 2 (max + 1 inventory boundary).
    Expected Outcome: Returns success=False with an inventory shortage error and does not update MongoDB.
    """
    mock_users_col.find_one.return_value = make_mock_user()

    edit_data = {
        "removed": {},
        "placed": {
            "table": [{"x": 4, "y": 1}, {"x": 4, "y": 2}, {"x": 4, "y": 3}]
        }
    }

    res = RoomAPI.validateNewLayout("user_123", edit_data)

    assert res["success"] is False
    assert "Not enough 'table' in inventory" in res["error"]
    mock_users_col.update_one.assert_not_called()


@patch("RoomAPI.users_col")
@pytest.mark.parametrize("bad_x, bad_y", [(0, 3), (7, 3), (3, 0), (3, 7), (-1, 2)])
def test_out_of_bounds_fails_fast(mock_users_col, bad_x, bad_y):
    """
    Test ID: RM-06
    Category: Boundary Testing (RoomAPI.validateNewLayout)
    Tests: Coordinates immediately outside the 1..6 grid bounds (0, 7, and negative values).
    Expected Outcome: Fails fast with success=False and an out-of-bounds error before querying or updating MongoDB.
    """
    edit_data = {
        "removed": {},
        "placed": {"lamp": [{"x": bad_x, "y": bad_y}]}
    }

    res = RoomAPI.validateNewLayout("user_123", edit_data)

    assert res["success"] is False
    assert "out of bounds" in res["error"]
    mock_users_col.find_one.assert_not_called()
    mock_users_col.update_one.assert_not_called()


# ==========================================
# ERROR HANDLING TESTING
# ==========================================

@patch("RoomAPI.users_col")
def test_bad_actor_remove_more_than_placed(mock_users_col):
    """
    Test ID: RM-07
    Category: Error Handling Testing (RoomAPI.validateNewLayout)
    Tests: Submitting a phantom removal for a chair coordinate (6, 6) that does not exist on the board.
    Expected Outcome: Returns success=False with an invalid removal error and skips MongoDB write.
    """
    mock_users_col.find_one.return_value = make_mock_user()

    edit_data = {
        "removed": {
            "chair": [{"x": 1, "y": 1}, {"x": 2, "y": 2}, {"x": 6, "y": 6}]
        },
        "placed": {}
    }

    res = RoomAPI.validateNewLayout("user_123", edit_data)

    assert res["success"] is False
    assert "Invalid removal" in res["error"]
    mock_users_col.update_one.assert_not_called()


@patch("RoomAPI.users_col")
def test_bad_actor_two_placed_items_same_coords(mock_users_col):
    """
    Test ID: RM-08
    Category: Error Handling Testing (RoomAPI.validateNewLayout)
    Tests: Attempting to place two different furniture items on the exact same tile (5, 5) in one request.
    Expected Outcome: Returns success=False with a tile collision error and skips MongoDB write.
    """
    mock_users_col.find_one.return_value = make_mock_user()

    edit_data = {
        "removed": {},
        "placed": {
            "table": [{"x": 5, "y": 5}],
            "lamp": [{"x": 5, "y": 5}]
        }
    }

    res = RoomAPI.validateNewLayout("user_123", edit_data)

    assert res["success"] is False
    assert "Tile collision at (5, 5)" in res["error"]
    mock_users_col.update_one.assert_not_called()


@patch("RoomAPI.users_col")
def test_bad_actor_remove_two_different_items_same_coords(mock_users_col):
    """
    Test ID: RM-09
    Category: Error Handling Testing (RoomAPI.validateNewLayout)
    Tests: Attempting to remove two different furniture types from the same tile (1, 1), where only a chair exists.
    Expected Outcome: Returns success=False with an invalid removal error and skips MongoDB write.
    """
    mock_users_col.find_one.return_value = make_mock_user()

    edit_data = {
        "removed": {
            "chair": [{"x": 1, "y": 1}],
            "bed": [{"x": 1, "y": 1}]
        },
        "placed": {}
    }

    res = RoomAPI.validateNewLayout("user_123", edit_data)

    assert res["success"] is False
    assert "Invalid removal" in res["error"]
    mock_users_col.update_one.assert_not_called()


@patch("RoomAPI.users_col")
def test_collision_with_existing_board_item(mock_users_col):
    """
    Test ID: RM-10
    Category: Error Handling Testing (RoomAPI.validateNewLayout)
    Tests: Placing a lamp onto tile (3, 3), which is already occupied by an unremoved bed.
    Expected Outcome: Returns success=False with a tile collision error at (3, 3) and skips MongoDB write.
    """
    mock_users_col.find_one.return_value = make_mock_user()

    edit_data = {
        "removed": {},
        "placed": {
            "lamp": [{"x": 3, "y": 3}]
        }
    }

    res = RoomAPI.validateNewLayout("user_123", edit_data)

    assert res["success"] is False
    assert "Tile collision at (3, 3)" in res["error"]
    mock_users_col.update_one.assert_not_called()


@patch("RoomAPI.users_col")
def test_boolean_coordinate_rejected_fails_fast(mock_users_col):
    """
    Test ID: RM-11
    Category: Error Handling Testing (RoomAPI.validateNewLayout)
    Tests: Passing a Python boolean (True, which subclasses int) as an x-coordinate.
    Expected Outcome: Fails fast with success=False and an integer-type error before hitting MongoDB.
    """
    edit_data = {
        "removed": {},
        "placed": {"lamp": [{"x": True, "y": 2}]}
    }

    res = RoomAPI.validateNewLayout("user_123", edit_data)

    assert res["success"] is False
    assert "must be integers" in res["error"]
    mock_users_col.find_one.assert_not_called()


@patch("RoomAPI.users_col")
def test_user_not_found(mock_users_col):
    """
    Test ID: RM-12
    Category: Error Handling Testing (RoomAPI.validateNewLayout)
    Tests: Updating a room for a UUID that does not exist in MongoDB (find_one returns None).
    Expected Outcome: Returns success=False with a user-not-found error without crashing or writing to DB.
    """
    mock_users_col.find_one.return_value = None

    edit_data = {"removed": {}, "placed": {"lamp": [{"x": 4, "y": 4}]}}
    res = RoomAPI.validateNewLayout("ghost_user", edit_data)

    assert res["success"] is False
    assert "not found" in res["error"]
    mock_users_col.update_one.assert_not_called()


# ==========================================
# FUNCTION 2: RoomAPI.visitRoom
# ==========================================

@patch("RoomAPI.users_col")
def test_visit_room_success_normalizes_code(mock_users_col):
    """
    Test ID: RM-13
    Category: Functionality Testing (RoomAPI.visitRoom)
    Tests: Visiting a friend's room with lowercase/padded room code ('  demo01  ').
    Expected Outcome: Normalizes code to 'DEMO01', returns username, room_code, placed_furniture, and pet without private data.
    """
    mock_users_col.find_one.return_value = {
        "username": "alex",
        "room_code": "DEMO01",
        "inventory": {
            "placed_furniture": {"plant": [{"x": 1, "y": 1}], "bed": [{"x": 3, "y": 2}]}
        },
        "pet": {"currentHunger": 90},
    }

    res = RoomAPI.visitRoom("  demo01  ")

    assert res["success"] is True
    assert res["room"]["username"] == "alex"
    assert res["room"]["room_code"] == "DEMO01"
    assert res["room"]["placed_furniture"]["bed"] == [{"x": 3, "y": 2}]
    assert res["room"]["pet"]["currentHunger"] == 90
    assert "password_hash" not in res["room"]
    assert "currency" not in res["room"]

    query_arg = mock_users_col.find_one.call_args[0][0]
    assert query_arg == {"room_code": "DEMO01"}


@patch("RoomAPI.users_col")
@pytest.mark.parametrize("bad_code", ["", "   ", "AB", "CODE_WAY_TOO_LONG_123", "BAD!@#"])
def test_visit_room_invalid_code_format(mock_users_col, bad_code):
    """
    Test ID: RM-14
    Category: Boundary Testing (RoomAPI.visitRoom)
    Tests: Malformed room codes (blank, < 4 chars, > 12 chars, or containing illegal symbols).
    Expected Outcome: Fails fast with 'Invalid room code format.' before querying MongoDB.
    """
    res = RoomAPI.visitRoom(bad_code)

    assert res["success"] is False
    assert "invalid room code format" in res["error"].lower()
    mock_users_col.find_one.assert_not_called()


@patch("RoomAPI.users_col")
def test_visit_room_not_found(mock_users_col):
    """
    Test ID: RM-15
    Category: Error Handling Testing (RoomAPI.visitRoom)
    Tests: Validly formatted 6-character room code that matches no user in MongoDB.
    Expected Outcome: Returns success=False with 'Room not found.'.
    """
    mock_users_col.find_one.return_value = None

    res = RoomAPI.visitRoom("ZZZZ99")

    assert res["success"] is False
    assert res["error"] == "Room not found."


# ==========================================
# FUNCTION 3: RoomAPI.feedPet
# ==========================================

@patch("RoomAPI.users_col")
def test_feed_pet_success(mock_users_col):
    """
    Test ID: RM-16
    Category: Functionality Testing (RoomAPI.feedPet)
    Tests: Feeding the pet with amount=2 (cost=140 coins, +20 hunger) when user has sufficient currency.
    Expected Outcome: Atomically deducts 140 coins, increases hunger, and returns updated currency and currentHunger.
    """
    mock_users_col.find_one_and_update.return_value = {
        "currency": 60,
        "pet": {"currentHunger": 80},
    }

    res = RoomAPI.feedPet(2, "user_123")

    assert res["success"] is True
    assert res["currency"] == 60
    assert res["currentHunger"] == 80

    query_arg = mock_users_col.find_one_and_update.call_args[0][0]
    assert query_arg["uuid"] == "user_123"
    assert query_arg["currency"] == {"$gte": 2 * RoomAPI.FOOD_COST}


@patch("RoomAPI.users_col")
def test_feed_pet_caps_hunger_at_max(mock_users_col):
    """
    Test ID: RM-17
    Category: Boundary Testing (RoomAPI.feedPet)
    Tests: Feeding the pet when hunger is near or at MAX_HUNGER (100).
    Expected Outcome: Pipeline enforces $min against MAX_HUNGER (100) and returns currentHunger capped at 100.
    """
    mock_users_col.find_one_and_update.return_value = {
        "currency": 30,
        "pet": {"currentHunger": 100},
    }

    res = RoomAPI.feedPet(1, "user_123")

    assert res["success"] is True
    assert res["currentHunger"] == RoomAPI.MAX_HUNGER
    pipeline = mock_users_col.find_one_and_update.call_args[0][1]
    assert pipeline[0]["$set"]["pet.currentHunger"]["$min"][0] == RoomAPI.MAX_HUNGER


@patch("RoomAPI.users_col")
@pytest.mark.parametrize("bad_amount", [0, -1, True, 1.5, "1"])
def test_feed_pet_invalid_amount_fails_fast(mock_users_col, bad_amount):
    """
    Test ID: RM-18
    Category: Boundary Testing (RoomAPI.feedPet)
    Tests: Non-positive, boolean, float, and string food purchase amounts.
    Expected Outcome: Fails fast with positive-integer validation error before touching MongoDB.
    """
    res = RoomAPI.feedPet(bad_amount, "user_123")

    assert res["success"] is False
    assert "positive integer" in res["error"].lower()
    mock_users_col.find_one_and_update.assert_not_called()


@patch("RoomAPI.users_col")
def test_feed_pet_overflow_and_invalid_uuid(mock_users_col):
    """
    Test ID: RM-19
    Category: Boundary Testing (RoomAPI.feedPet)
    Tests: Exceeding MongoDB 64-bit integer cost range and passing blank/non-string UUIDs.
    Expected Outcome: Both fail fast without querying MongoDB.
    """
    res_overflow = RoomAPI.feedPet(10**18, "user_123")
    assert res_overflow["success"] is False
    assert "too large" in res_overflow["error"].lower()

    res_blank_uuid = RoomAPI.feedPet(1, "   ")
    assert res_blank_uuid["success"] is False
    assert "invalid user uuid" in res_blank_uuid["error"].lower()

    mock_users_col.find_one_and_update.assert_not_called()


@patch("RoomAPI.users_col")
def test_feed_pet_user_not_found_and_insufficient_funds(mock_users_col):
    """
    Test ID: RM-20
    Category: Error Handling Testing (RoomAPI.feedPet)
    Tests: Feeding pet for a nonexistent user and for a user with currency < FOOD_COST (70).
    Expected Outcome: Returns 'User not found.' and 'Insufficient funds.' respectively.
    """
    mock_users_col.find_one_and_update.return_value = None
    mock_users_col.find_one.return_value = None
    res_missing = RoomAPI.feedPet(1, "ghost_user")
    assert res_missing["success"] is False
    assert res_missing["error"] == "User not found."

    mock_users_col.find_one.return_value = {"currency": 20, "pet": {"currentHunger": 50}}
    res_poor = RoomAPI.feedPet(1, "user_123")
    assert res_poor["success"] is False
    assert res_poor["error"] == "Insufficient funds."


@patch("RoomAPI.users_col")
def test_feed_pet_database_error_handled(mock_users_col):
    """
    Test ID: RM-21
    Category: Error Handling Testing (RoomAPI.feedPet)
    Tests: Catching PyMongoError during atomic feedPet database transaction.
    Expected Outcome: Gracefully returns success=False with database error message instead of raising.
    """
    from pymongo.errors import PyMongoError
    mock_users_col.find_one_and_update.side_effect = PyMongoError("connection lost")

    res = RoomAPI.feedPet(1, "user_123")

    assert res["success"] is False
    assert "database error" in res["error"].lower()