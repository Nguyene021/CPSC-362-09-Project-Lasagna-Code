# Pawgress

**Pawgress** is a gamified personal task-tracking web application that pairs real-world productivity with a virtual pet and customizable room. Users complete daily or custom tasks by submitting photo evidence verified by the Google Gemini API, earn in-game currency, buy furniture, decorate a 6x6 pet room, feed their pet, and visit friends' rooms using 6-character room codes.

* **Demo Video:** *https://www.youtube.com/watch?v=dWZA8lMEekA*
* **Repository:** [CPSC-362-09-Project-Lasagna-Code](https://github.com/Nguyene021/CPSC-362-09-Project-Lasagna-Code)
* **Course:** CPSC 362 - Software Engineering (Fall 2026)

## Core Features

* **User Authentication & Sessions**
  * Account registration, login, and logout backed by `bcrypt` password hashing.
  * Case-insensitive unique usernames (`username_lower`), unique UUIDs, and unique 6-character alphanumeric room codes enforced at both the application and MongoDB index levels.
  * Persistent client sessions via `localStorage`.
* **AI-Powered Task Management**
  * **Custom Tasks:** Calendar date selector (current/future dates only) and 12-hour AM/PM time picker converted to 24-hour military time (`YYYY-MM-DD HH:MM`) on the backend. Google Gemini automatically scores task difficulty (1-50 points) to assign balanced coin rewards (capped at 10 active tasks).
  * **Daily Tasks:** Automatically assigns up to 2 random tasks per calendar day from a 25-task pool (10-25 coins each), tracked via `last_daily_date` to prevent duplicate assignment on repeat logins.
  * **Photo Verification:** Supports JPEG, PNG, and WEBP uploads (up to 10 MB). Verified tasks atomically award coins and clear from the user's active list.
  * **Lazy Expiration & Hunger Penalty:** Opening the Tasks tab or logging in automatically purges expired tasks, displays a summary modal listing expired items, and deducts pet hunger (`-5` per expired task, capped at `-70` and floored at `0`).
* **Virtual Shop**
  * Browse a 10-item furniture catalog and purchase items with server-side balance verification and quantity clamping (`1-99` per purchase).
* **Pet Room, Feeding & Social Visiting**
  * **6x6 Room Editor:** Click-to-place furniture grid with batched saves and backend bounds, collision, and inventory ownership validation.
  * **Pet Care:** View pet hunger status and spend coins (`70` coins per `+10` hunger, capped at `100`) to feed your pet.
  * **Friend Room Visiting:** Enter another user's 6-character room code to render their layout in read-only mode without exposing private account data.

## Tech Stack

| Layer | Technologies |
| ----- | ----- |
| **Frontend** | React, Vite, Tailwind CSS, Lucide React |
| **Backend** | Python 3.10+, FastAPI, Uvicorn, Pydantic, PyMongo, `bcrypt`, Pillow |
| **Database** | MongoDB Atlas |
| **AI Services** | Google Gemini API (`google-genai`) |
| **Testing** | `pytest`, `pytest-cov`, `unittest.mock`, Playwright |

## Project Structure

```text
├── backend/                  # FastAPI server, business logic, & unit tests
│   ├── main.py               # API routes & request schemas
│   ├── database.py           # MongoDB Atlas connection setup
│   ├── AuthAPI.py            # Registration, login, bcrypt hashing, unique indexing
│   ├── TaskAPI.py            # Custom/daily tasks, expiration checks, AI verification
│   ├── GeminiAPI.py          # Prompting, task scoring, photo verification, & fallback chain
│   ├── StoreAPI.py           # Furniture catalog & purchase validation (1-99 clamp)
│   ├── RoomAPI.py            # 6x6 layout validation, friend visiting, pet feeding
│   └── test_*.py             # Automated pytest unit test suites
└── frontend/                 # React client & E2E tests
    ├── src/
    │   ├── App.jsx           # Global state, session handling, tab navigation
    │   ├── LoginUI.jsx       # Login & account registration interface
    │   ├── TaskUI.jsx        # Task list, date/time creator, proof upload, expired modal
    │   ├── StoreUI.jsx       # Furniture shop & quantity controls
    │   └── RoomUI.jsx        # 6x6 room editor, pet feeding modal, friend room viewer
    └── tests/
        └── pawgress.spec.js  # Playwright full-stack E2E test suite
```

## Local Setup & Installation

### Prerequisites

* **Python 3.10+**
* **Node.js 18+** and `npm`
* **MongoDB** (local instance or MongoDB Atlas connection string)
* **Google Gemini API Key**

### 1. Clone the Repository

```bash
git clone [https://github.com/Nguyene021/CPSC-362-09-Project-Lasagna-Code.git](https://github.com/Nguyene021/CPSC-362-09-Project-Lasagna-Code.git)
cd CPSC-362-09-Project-Lasagna-Code
```

### 2. Backend Setup

Navigate to the backend folder and create a `.env` file with your credentials:

```env
MONGO_URL=your_mongodb_connection_string
GEMINI_API_KEY=your_google_gemini_api_key
```

Install Python dependencies and start the FastAPI server:

```bash
cd backend
pip install fastapi uvicorn pymongo certifi python-dotenv pydantic bcrypt pillow google-genai python-multipart
uvicorn main:app --reload
```

The backend will run at `http://127.0.0.1:8000` (interactive Swagger docs available at `http://127.0.0.1:8000/docs`).

### 3. Frontend Setup

In a separate terminal, navigate to the frontend directory, install packages, and start the Vite dev server:

```bash
cd frontend
npm install
npm run dev
```

Open the local URL printed by Vite (typically `http://localhost:5173`) in your browser.
*Note: Start the FastAPI backend server before launching the frontend dev server.*

## Key API Endpoints

| Method | Endpoint | Description |
| ----- | ----- | ----- |
| `POST` | `/auth/register` | Create a new account with unique username, UUID, room code, and starter daily tasks |
| `POST` | `/auth/login` | Authenticate user, sync expired tasks, assign daily tasks if new day |
| `GET` | `/user/{uuid}` | Fetch sanitized user profile (excluding `password_hash`) with synced tasks |
| `POST` | `/tasks/create` | Create a custom task (converts 12h AM/PM to military time, scores via Gemini) |
| `POST` | `/tasks/complete` | Upload image proof (`multipart/form-data`) for Gemini verification and coin payout |
| `POST` | `/tasks/check-expired/{uuid}` | Remove expired tasks, apply pet hunger penalty, return expired list |
| `GET` | `/shop/items` | Return the purchasable furniture catalog to showcase in the shop |
| `POST` | `/shop/buy` | Purchase furniture (clamped 1-99) with server-side balance check |
| `POST` | `/room/update` | Validate and save 6x6 furniture layout |
| `GET` | `/room/visit/{room_code}` | Fetch read-only room layout by 6-character room code |
| `POST` | `/pet/feed` | Spend coins to restore pet hunger (capped at 100) |

## Running Tests

### Backend Unit Tests (`pytest`)

From the `backend/` directory:

```bash
python -m pip install pytest pytest-cov httpx
python -m pytest --cov=AuthAPI --cov=TaskAPI --cov=StoreAPI --cov=RoomAPI --cov=GeminiAPI --cov-branch
```

### Full-Stack End-to-End Tests (`Playwright`)

With both the FastAPI backend and Vite frontend running, execute from the `frontend/` directory:

```bash
npx playwright test --workers=1 --reporter=list,html
npx playwright show-report
```

## Demo Walkthrough

1. **Account Creation & Persistence:** Register a new account, reload to verify `localStorage` persistence, log out, and log back in to confirm `bcrypt` authentication and MongoDB state restoration.
2. **Daily & Custom Tasks:** View the 2 auto-assigned daily tasks (without duplication on re-login), create a custom task using the calendar + 12-hour AM/PM picker, and upload photo proof for Google Gemini verification to earn coins.
3. **Shop & Furniture Purchase:** Open the Shop tab, verify unaffordable items are disabled, purchase furniture items (protected by balance checks and a 1-99 quantity clamp), and observe the updated coin balance.
4. **Pet Room Editing:** Open the Pet Room tab, enter Edit mode, place purchased furniture on the 6x6 grid, and click **Done Editing** to persist the layout.
5. **Task Expiration & Pet Feeding:** When a task passes its due time and the user returns to the Tasks tab, the Expired Tasks modal lists the expired task and deducts pet hunger. Return to the Pet Room to spend coins and feed the pet back up to 100 hunger.
6. **Friend Room Visiting:** Click **Visit**, enter another user's 6-character room code, and view their customized room in read-only mode.

## Troubleshooting / FAQ

* **Login fails for old test accounts:** Accounts created prior to `AuthAPI.py` lack `password_hash` and `username_lower` fields. Register a new account via the UI or hit `POST /test/reset` to re-seed the demo account (`mikey` / `password123`).
* **Photo verification rejected or slow:** Ensure uploads are JPEG, PNG, or WEBP under 10 MB, and verify `GEMINI_API_KEY` is active and within free-tier rate limits.
* **Daily tasks didn't refresh:** Daily tasks assign once per calendar date (`YYYY-MM-DD`) and respect the 10-active-task limit.

## Team - Lasagna Code

* **Kihyun Won** - Product Manager / Full-Stack Integration / Frontend Developer
* **Matthew Rabbady** - Backend Developer
* **Mikey Vu** - Backend Developer (Gemini API) / UI/UX & Sprite Designer
* **Eric Nguyen** - Documentation / Technical Writer / Backend Developer
* **Jai Sharma** - Frontend Developer / QA & Testing / Presentation Overseer