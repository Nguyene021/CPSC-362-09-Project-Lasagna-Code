import { useState, useEffect, useCallback } from 'react';
import { User, Coins, CheckSquare, Home, Store, LogOut } from 'lucide-react';
import TaskUI from './TaskUI';
import RoomUI from './RoomUI';
import StoreUI from './StoreUI';
import LoginUI from './LoginUI';

const API_BASE = 'http://127.0.0.1:8000';
const STORAGE_KEY = 'pawgress_uuid';

export default function App() {
  const [userUuid, setUserUuid] = useState(() => localStorage.getItem(STORAGE_KEY) || '');
  const [hydrated, setHydrated] = useState(false);

  const [activeTab, setActiveTab] = useState('tasks');
  const [username, setUsername] = useState('');
  const [roomCode, setRoomCode] = useState('');
  const [coins, setCoins] = useState(0);
  const [tasks, setTasks] = useState({});
  const [inventory, setInventory] = useState({ total_owned: {}, placed_furniture: {} });
  const [pet, setPet] = useState({ currentHunger: 100 });
  const [expiredNotice, setExpiredNotice] = useState(null);

  const applyUserPayload = useCallback((data) => {
    const u = data.user;
    setUsername(u.username ?? '');
    setRoomCode(u.room_code ?? '');
    setCoins(u.currency ?? 0);
    setTasks(u.taskDict ?? {});
    setInventory(u.inventory ?? { total_owned: {}, placed_furniture: {} });
    setPet(u.pet ?? { currentHunger: 100 });

    if (data.expired_tasks && data.expired_tasks.length > 0) {
      setExpiredNotice({
        tasks: data.expired_tasks,
        hungerLost: data.hunger_lost ?? 0,
      });
    }
  }, []);

  const handleLogout = useCallback(() => {
    localStorage.removeItem(STORAGE_KEY);
    setUserUuid('');
    setHydrated(false);
    setActiveTab('tasks');
    setUsername('');
    setRoomCode('');
    setCoins(0);
    setTasks({});
    setInventory({ total_owned: {}, placed_furniture: {} });
    setPet({ currentHunger: 100 });
    setExpiredNotice(null);
  }, []);

  const fetchUser = useCallback(async (targetUuid = userUuid) => {
    if (!targetUuid) return;
    try {
      const res = await fetch(`${API_BASE}/user/${targetUuid}`);
      const data = await res.json();
      if (data.success && data.user) {
        applyUserPayload(data);
        setHydrated(true);
      } else {
        // Saved session no longer exists in DB
        handleLogout();
      }
    } catch (err) {
      console.error('Failed to load user:', err);
    }
  }, [userUuid, applyUserPayload, handleLogout]);

  useEffect(() => {
    if (userUuid && !hydrated) {
      fetchUser(userUuid);
    }
  }, [userUuid, hydrated, fetchUser]);

  const handleAuthSuccess = (data) => {
    localStorage.setItem(STORAGE_KEY, data.user.uuid);
    applyUserPayload(data);
    setHydrated(true);
    setUserUuid(data.user.uuid);
    setActiveTab('tasks');
  };

  if (!userUuid) {
    return <LoginUI apiBase={API_BASE} onAuthSuccess={handleAuthSuccess} />;
  }

  return (
    <div className="min-h-screen bg-paw-base flex items-center justify-center p-6">
      <div className="w-[700px] h-[700px] bg-paw-panel border-2 border-paw-dark rounded-2xl overflow-hidden flex flex-col shadow-xl">

        {/* TOP HEADER BAR */}
        <div className="h-16 border-b-2 border-paw-dark flex items-center justify-between px-6 bg-paw-base/50">
          <span className="font-black text-paw-dark text-xl tracking-wide">Pawgress</span>

          <div className="flex items-center space-x-3">
            <div className="flex items-center space-x-2 bg-paw-panel px-3 py-1 rounded-full border-2 border-paw-dark/30 shadow-sm">
              <User size={18} className="text-paw-dark" />
              <span className="font-bold text-sm text-paw-dark">{username}</span>
            </div>
            <div className="flex items-center space-x-2 bg-paw-panel px-3 py-1 rounded-full border-2 border-paw-dark/30 shadow-sm">
              <Coins size={18} className="text-paw-dark" />
              <span data-testid="coin-balance" className="font-bold text-sm text-paw-dark">
                {coins}
              </span>
            </div>
            <button
              type="button"
              data-testid="logout-btn"
              onClick={handleLogout}
              title="Log out"
              className="flex items-center space-x-1.5 bg-paw-panel px-3 py-1 rounded-full border-2 border-paw-dark/40 text-paw-dark hover:bg-paw-dark hover:text-paw-panel transition-colors shadow-sm"
            >
              <LogOut size={15} />
              <span className="font-bold text-xs">Logout</span>
            </button>
          </div>
        </div>

        {/* BOTTOM WRAPPER */}
        <div className="flex flex-1 overflow-hidden">

          {/* LEFT SIDEBAR */}
          <div className="w-48 border-r-2 border-paw-dark p-4 bg-paw-base/30 flex flex-col space-y-3">
            <button
              data-testid="tab-tasks"
              onClick={() => setActiveTab('tasks')}
              className={`flex items-center space-x-3 w-full px-4 py-3 rounded-xl font-bold transition-all ${
                activeTab === 'tasks' ? 'bg-paw-dark text-paw-panel shadow-inner' : 'text-paw-dark hover:bg-paw-dark/10'
              }`}
            >
              <CheckSquare size={20} />
              <span>Tasks</span>
            </button>

            <button
              data-testid="tab-room"
              onClick={() => setActiveTab('pet_room')}
              className={`flex items-center space-x-3 w-full px-4 py-3 rounded-xl font-bold transition-all ${
                activeTab === 'pet_room' ? 'bg-paw-dark text-paw-panel shadow-inner' : 'text-paw-dark hover:bg-paw-dark/10'
              }`}
            >
              <Home size={20} />
              <span>Pet Room</span>
            </button>

            <button
              data-testid="tab-store"
              onClick={() => setActiveTab('store')}
              className={`flex items-center space-x-3 w-full px-4 py-3 rounded-xl font-bold transition-all ${
                activeTab === 'store' ? 'bg-paw-dark text-paw-panel shadow-inner' : 'text-paw-dark hover:bg-paw-dark/10'
              }`}
            >
              <Store size={20} />
              <span>Shop</span>
            </button>
          </div>

          {/* MAIN CONTENT AREA */}
          <div className="flex-1 p-6 bg-paw-panel overflow-y-auto">
            {activeTab === 'tasks' && (
              <TaskUI
                apiBase={API_BASE}
                uuid={userUuid}
                tasks={tasks}
                setTasks={setTasks}
                setCoins={setCoins}
                setPet={setPet}
                expiredNotice={expiredNotice}
                setExpiredNotice={setExpiredNotice}
              />
            )}

            {activeTab === 'pet_room' && (
              <RoomUI
                pet={pet}
                currency={coins}
                apiBase={API_BASE}
                uuid={userUuid}
                username={username}
                roomCode={roomCode}
                inventory={inventory}
                refreshUser={() => fetchUser(userUuid)}
              />
            )}

            {activeTab === 'store' && (
              <StoreUI
                apiBase={API_BASE}
                uuid={userUuid}
                coins={coins}
                setCoins={setCoins}
                inventory={inventory}
                setInventory={setInventory}
              />
            )}
          </div>

        </div>
      </div>
    </div>
  );
}