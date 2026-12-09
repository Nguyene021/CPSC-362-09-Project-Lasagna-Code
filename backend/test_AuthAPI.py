import pytest
from unittest.mock import patch, MagicMock
from pymongo.errors import DuplicateKeyError
from AuthAPI import AuthAPI, STARTER_COINS


# ==========================================
# PASSWORD HASHING & VERIFICATION
# ==========================================

def test_hash_and_verify_password_roundtrip():
    """
    Test ID: AU-01
    Category: Functionality Testing (AuthAPI.hash_password / verify_password)
    Tests: Hashing a plaintext password with bcrypt and verifying matching, wrong, and malformed hashes.
    Expected Outcome: Matching password returns True; wrong password and malformed hash safely return False.
    """
    hashed = AuthAPI.hash_password("securePass123")

    assert hashed != "securePass123"
    assert AuthAPI.verify_password("securePass123", hashed) is True
    assert AuthAPI.verify_password("wrongPass123", hashed) is False
    assert AuthAPI.verify_password("securePass123", "not_a_valid_bcrypt_hash") is False


# ==========================================
# FUNCTION 1: AuthAPI.register
# ==========================================

@patch("AuthAPI.TaskAPI.assignDailyTasks")
@patch("AuthAPI.users_col")
def test_register_success(mock_users_col, mock_assign_daily):
    """
    Test ID: AU-02
    Category: Functionality Testing (AuthAPI.register)
    Tests: Registering a valid new account with unique username and valid password.
    Expected Outcome: Inserts bcrypt-hashed user with 100 starter coins, 100 hunger, 6-char room code,
                      assigns initial daily tasks, and returns sanitized profile without password_hash.
    """
    inserted_docs = []

    def fake_insert(doc):
        inserted_docs.append(doc)
        return MagicMock()

    def fake_find_one(query, projection=None):
        # Final lookup fetching the clean user profile
        if projection == {"_id": 0, "password_hash": 0} and inserted_docs:
            doc = dict(inserted_docs[0])
            doc.pop("password_hash", None)
            return doc
        return None

    mock_users_col.insert_one.side_effect = fake_insert
    mock_users_col.find_one.side_effect = fake_find_one

    res = AuthAPI.register("Kihyun_01", "password123")

    assert res["success"] is True
    assert res["expired_tasks"] == []
    assert res["hunger_lost"] == 0
    assert "password_hash" not in res["user"]
    assert res["user"]["username"] == "Kihyun_01"
    assert res["user"]["username_lower"] == "kihyun_01"
    assert res["user"]["currency"] == STARTER_COINS
    assert res["user"]["pet"]["currentHunger"] == 100
    assert len(res["user"]["room_code"]) == 6

    # Verify stored DB document has a valid bcrypt hash, not plaintext
    assert len(inserted_docs) == 1
    assert inserted_docs[0]["password_hash"] != "password123"
    assert AuthAPI.verify_password("password123", inserted_docs[0]["password_hash"]) is True
    mock_assign_daily.assert_called_once_with(inserted_docs[0]["uuid"])


@patch("AuthAPI.users_col")
@pytest.mark.parametrize("bad_username", ["ab", "a" * 21, "bad user", "user!@#", "   "])
def test_register_invalid_username_format(mock_users_col, bad_username):
    """
    Test ID: AU-03
    Category: Boundary Testing (AuthAPI.register)
    Tests: Usernames shorter than 3 chars, longer than 20 chars, or containing illegal characters/spaces.
    Expected Outcome: Fails fast with success=False and username format error without querying MongoDB.
    """
    res = AuthAPI.register(bad_username, "password123")

    assert res["success"] is False
    assert "3-20 characters" in res["error"]
    mock_users_col.find_one.assert_not_called()
    mock_users_col.insert_one.assert_not_called()


@patch("AuthAPI.users_col")
def test_register_password_length_bounds(mock_users_col):
    """
    Test ID: AU-04
    Category: Boundary Testing (AuthAPI.register)
    Tests: Password shorter than 6 characters (5) and exceeding bcrypt's 72-byte limit (73 bytes).
    Expected Outcome: Both inputs are rejected with password length errors before querying MongoDB.
    """
    res_short = AuthAPI.register("valid_user", "12345")
    assert res_short["success"] is False
    assert "at least 6 characters" in res_short["error"].lower()

    res_long = AuthAPI.register("valid_user", "a" * 73)
    assert res_long["success"] is False
    assert "72 bytes or fewer" in res_long["error"].lower()

    mock_users_col.find_one.assert_not_called()


@patch("AuthAPI.users_col")
def test_register_duplicate_username_case_insensitive(mock_users_col):
    """
    Test ID: AU-05
    Category: Error Handling Testing (AuthAPI.register)
    Tests: Registering 'MiKeY' when 'mikey' already exists under username_lower.
    Expected Outcome: Returns success=False with 'Username is already taken.' and skips insert_one.
    """
    mock_users_col.find_one.return_value = {"_id": "existing_id"}

    res = AuthAPI.register("MiKeY", "password123")

    assert res["success"] is False
    assert "already taken" in res["error"].lower()
    mock_users_col.find_one.assert_called_once_with({"username_lower": "mikey"}, {"_id": 1})
    mock_users_col.insert_one.assert_not_called()


@patch("AuthAPI.TaskAPI.assignDailyTasks")
@patch("AuthAPI.users_col")
def test_register_duplicate_key_race_condition(mock_users_col, mock_assign_daily):
    """
    Test ID: AU-06
    Category: Error Handling Testing (AuthAPI.register)
    Tests: Concurrent registration hitting MongoDB unique index (DuplicateKeyError on insert_one).
    Expected Outcome: Gracefully catches DuplicateKeyError, returns success=False, and does not assign daily tasks.
    """
    mock_users_col.find_one.return_value = None
    mock_users_col.insert_one.side_effect = DuplicateKeyError("E11000 duplicate key error")

    res = AuthAPI.register("race_user", "password123")

    assert res["success"] is False
    assert "already taken" in res["error"].lower()
    mock_assign_daily.assert_not_called()


# ==========================================
# FUNCTION 2: AuthAPI.login
# ==========================================

@patch("AuthAPI.TaskAPI.assignDailyTasks")
@patch("AuthAPI.TaskAPI.checkExpiredTasks")
@patch("AuthAPI.users_col")
def test_login_success_and_task_sync(mock_users_col, mock_check_expired, mock_assign_daily):
    """
    Test ID: AU-07
    Category: Functionality Testing (AuthAPI.login)
    Tests: Logging in with valid credentials (mixed-case username) and syncing expired/daily tasks.
    Expected Outcome: Verifies bcrypt hash, runs checkExpiredTasks then assignDailyTasks, and returns sanitized user + expired summary.
    """
    pw_hash = AuthAPI.hash_password("secret123")
    stored_user = {
        "uuid": "user_abc",
        "username": "Mikey",
        "username_lower": "mikey",
        "password_hash": pw_hash,
        "room_code": "TEST01",
        "currency": 150,
        "pet": {"currentHunger": 95},
    }
    clean_user = {k: v for k, v in stored_user.items() if k != "password_hash"}

    mock_users_col.find_one.side_effect = [stored_user, clean_user]
    mock_check_expired.return_value = {
        "success": True,
        "expired_tasks": [{"taskID": "task_1", "name": "Old task"}],
        "hunger_lost": 5,
    }

    res = AuthAPI.login("  MIKEY  ", "secret123")

    assert res["success"] is True
    assert "password_hash" not in res["user"]
    assert res["user"]["uuid"] == "user_abc"
    assert len(res["expired_tasks"]) == 1
    assert res["hunger_lost"] == 5
    mock_check_expired.assert_called_once_with("user_abc")
    mock_assign_daily.assert_called_once_with("user_abc")


@patch("AuthAPI.users_col")
@pytest.mark.parametrize("username, password", [("", "password123"), ("   ", "password123"), ("mikey", "")])
def test_login_missing_fields(mock_users_col, username, password):
    """
    Test ID: AU-08
    Category: Boundary Testing (AuthAPI.login)
    Tests: Submitting blank username or empty password to login.
    Expected Outcome: Fails fast with success=False and required-fields error without querying MongoDB.
    """
    res = AuthAPI.login(username, password)

    assert res["success"] is False
    assert "required" in res["error"].lower()
    mock_users_col.find_one.assert_not_called()


@patch("AuthAPI.TaskAPI.checkExpiredTasks")
@patch("AuthAPI.users_col")
def test_login_user_not_found_or_legacy_account(mock_users_col, mock_check_expired):
    """
    Test ID: AU-09
    Category: Error Handling Testing (AuthAPI.login)
    Tests: Logging into a nonexistent username and a legacy DB document lacking password_hash.
    Expected Outcome: Both return generic 'Invalid username or password.' without triggering task sync.
    """
    mock_users_col.find_one.return_value = None
    res_missing = AuthAPI.login("ghost_user", "password123")
    assert res_missing["success"] is False
    assert "invalid username or password" in res_missing["error"].lower()

    mock_users_col.find_one.return_value = {"uuid": "legacy_1", "username": "old_user"}
    res_legacy = AuthAPI.login("old_user", "password123")
    assert res_legacy["success"] is False
    assert "invalid username or password" in res_legacy["error"].lower()

    mock_check_expired.assert_not_called()


@patch("AuthAPI.TaskAPI.assignDailyTasks")
@patch("AuthAPI.TaskAPI.checkExpiredTasks")
@patch("AuthAPI.users_col")
def test_login_wrong_password(mock_users_col, mock_check_expired, mock_assign_daily):
    """
    Test ID: AU-10
    Category: Error Handling Testing (AuthAPI.login)
    Tests: Submitting an incorrect password for an existing registered account.
    Expected Outcome: Returns success=False with 'Invalid username or password.' and skips all task sync calls.
    """
    mock_users_col.find_one.return_value = {
        "uuid": "user_abc",
        "username": "mikey",
        "username_lower": "mikey",
        "password_hash": AuthAPI.hash_password("correct_pass"),
    }

    res = AuthAPI.login("mikey", "wrong_pass")

    assert res["success"] is False
    assert "invalid username or password" in res["error"].lower()
    mock_check_expired.assert_not_called()
    mock_assign_daily.assert_not_called()