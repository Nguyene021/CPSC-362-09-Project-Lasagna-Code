from database import users_col

users_col.delete_many({})

users_col.insert_many([
    {
        "uuid": "e2e_test_user",
        "username": "mikey",
        "room_code": "A7X9-B2",
        "currency": 100,
        "pet": {"name": "Mochi", "currentHunger": 80},
        "inventory": {
            "total_owned": {"plant": 2, "bed": 1},
            "placed_furniture": {"plant": [{"x": 2, "y": 2}]},
        },
        "taskDict": {},
    },
    {
        "uuid": "friend_demo_user",
        "username": "alex",
        "room_code": "DEMO01",
        "currency": 50,
        "pet": {"name": "Boba", "currentHunger": 90},
        "inventory": {
            "total_owned": {"plant": 2, "bed": 1},
            "placed_furniture": {
                "plant": [{"x": 1, "y": 1}, {"x": 6, "y": 6}],
                "bed": [{"x": 3, "y": 2}],
            },
        },
        "taskDict": {},
    },
])

print("Database reset complete.")