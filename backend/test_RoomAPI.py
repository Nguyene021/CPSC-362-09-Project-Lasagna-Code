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
# HAPPY PATHS (BASE CASES)
# ==========================================

@patch("RoomAPI.users_col")
def test_base_remove_two_and_add_two_new_spots(mock_users_col):
    """Base Case 1: Remove 2 items and place 2 new items on previously empty tiles."""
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
    assert "chair" not in res["placed_furniture"]  # Empty list cleaned up
    assert res["placed_furniture"]["table"] == [{"x": 4, "y": 4}]
    assert res["placed_furniture"]["lamp"] == [{"x": 5, "y": 5}]
    assert res["placed_furniture"]["bed"] == [{"x": 3, "y": 3}]
    mock_users_col.update_one.assert_called_once()


@patch("RoomAPI.users_col")
def test_base_replace_two_items_same_spots(mock_users_col):
    """Base Case 2: Remove 2 items and place 2 different items on those exact same tiles."""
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
    """Extra Happy Path: Moving an item when total_owned == 1 succeeds."""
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
# BAD ACTOR & EDGE CASES
# ==========================================

@patch("RoomAPI.users_col")
def test_bad_actor_remove_more_than_placed(mock_users_col):
    """Edge Case 1: Trying to remove more items than exist on the board (phantom/duplicate removal)."""
    mock_users_col.find_one.return_value = make_mock_user()

    edit_data = {
        "removed": {
            # Only 2 chairs are placed; trying to remove 3 (including a fake coordinate)
            "chair": [{"x": 1, "y": 1}, {"x": 2, "y": 2}, {"x": 6, "y": 6}]
        },
        "placed": {}
    }

    res = RoomAPI.validateNewLayout("user_123", edit_data)

    assert res["success"] is False
    assert "Invalid removal" in res["error"]
    mock_users_col.update_one.assert_not_called()


@patch("RoomAPI.users_col")
def test_bad_actor_place_more_than_owned(mock_users_col):
    """Edge Case 2: Placing more of an item than total_owned allows."""
    mock_users_col.find_one.return_value = make_mock_user()

    edit_data = {
        "removed": {},
        "placed": {
            # User only owns 2 tables total
            "table": [{"x": 4, "y": 1}, {"x": 4, "y": 2}, {"x": 4, "y": 3}]
        }
    }

    res = RoomAPI.validateNewLayout("user_123", edit_data)

    assert res["success"] is False
    assert "Not enough 'table' in inventory" in res["error"]
    mock_users_col.update_one.assert_not_called()


@patch("RoomAPI.users_col")
def test_bad_actor_two_placed_items_same_coords(mock_users_col):
    """Edge Case 3: Placing 2 different items onto the exact same coordinates in one request."""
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
    """Edge Case 4: Trying to remove 2 different items from the same coordinate."""
    mock_users_col.find_one.return_value = make_mock_user()

    edit_data = {
        "removed": {
            "chair": [{"x": 1, "y": 1}],
            "bed": [{"x": 1, "y": 1}]  # Bed is at (3, 3), not (1, 1)
        },
        "placed": {}
    }

    res = RoomAPI.validateNewLayout("user_123", edit_data)

    assert res["success"] is False
    assert "Invalid removal" in res["error"]
    mock_users_col.update_one.assert_not_called()


@patch("RoomAPI.users_col")
def test_collision_with_existing_board_item(mock_users_col):
    """Extra Edge Case: Placing a new item on top of an already-placed unremoved item."""
    mock_users_col.find_one.return_value = make_mock_user()

    edit_data = {
        "removed": {},
        "placed": {
            "lamp": [{"x": 3, "y": 3}]  # Bed is already at (3, 3)
        }
    }

    res = RoomAPI.validateNewLayout("user_123", edit_data)

    assert res["success"] is False
    assert "Tile collision at (3, 3)" in res["error"]
    mock_users_col.update_one.assert_not_called()


@patch("RoomAPI.users_col")
@pytest.mark.parametrize("bad_x, bad_y", [(0, 3), (7, 3), (3, 0), (3, 7), (-1, 2)])
def test_out_of_bounds_fails_fast(mock_users_col, bad_x, bad_y):
    """Extra Edge Case: Out-of-bounds coordinates rejected before hitting MongoDB."""
    edit_data = {
        "removed": {},
        "placed": {"lamp": [{"x": bad_x, "y": bad_y}]}
    }

    res = RoomAPI.validateNewLayout("user_123", edit_data)

    assert res["success"] is False
    assert "out of bounds" in res["error"]
    mock_users_col.find_one.assert_not_called()
    mock_users_col.update_one.assert_not_called()


@patch("RoomAPI.users_col")
def test_boolean_coordinate_rejected_fails_fast(mock_users_col):
    """Extra Edge Case: Python bool (True == 1) is rejected before hitting MongoDB."""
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
    """Extra Edge Case: Missing user returns clean error without crashing."""
    mock_users_col.find_one.return_value = None

    edit_data = {"removed": {}, "placed": {"lamp": [{"x": 4, "y": 4}]}}
    res = RoomAPI.validateNewLayout("ghost_user", edit_data)

    assert res["success"] is False
    assert "not found" in res["error"]
    mock_users_col.update_one.assert_not_called()