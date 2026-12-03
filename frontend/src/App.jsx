import { useState, useEffect } from 'react';
import { User, Coins, CheckSquare, Home, Store } from 'lucide-react';
import TaskUI from './TaskUI';
import RoomUI from './RoomUI';

const API_BASE = 'http://127.0.0.1:8000';
const USER_UUID = 'e2e_test_user';

export default function App() {
  const [activeTab, setActiveTab] = useState('tasks');
  const [username, setUsername] = useState('mikey');
  const [roomCode, setRoomCode] = useState('');
  const [coins, setCoins] = useState(0);
  const [tasks, setTasks] = useState({});
  const [inventory, setInventory] = useState({ total_owned: {}, placed_furniture: {} });

  const fetchUser = async () => {
    try {
      const res = await fetch(`${API_BASE}/user/${USER_UUID}`);
      const data = await res.json();
      if (data.success && data.user) {
        setUsername(data.user.username ?? 'mikey');
        setRoomCode(data.user.room_code ?? '');
        setCoins(data.user.currency ?? 0);
        setTasks(data.user.taskDict ?? {});
        setInventory(data.user.inventory ?? { total_owned: {}, placed_furniture: {} });
      }
    } catch (err) {
      console.error('Failed to load user:', err);
    }
  };

  useEffect(() => {
    fetchUser();
  }, []);

  return (
    <div className="min-h-screen bg-paw-base flex items-center justify-center p-6">
      <div className="w-[700px] h-[700px] bg-paw-panel border-2 border-paw-dark rounded-2xl overflow-hidden flex flex-col shadow-xl">

        {/* TOP HEADER BAR */}
        <div className="h-16 border-b-2 border-paw-dark flex items-center justify-between px-6 bg-paw-base/50">
          <span className="font-black text-paw-dark text-xl tracking-wide">Pawgress</span>

          <div className="flex items-center space-x-4">
            <div className="flex items-center space-x-2 bg-paw-panel px-3 py-1 rounded-full border-2 border-paw-dark/30 shadow-sm">
              <User size={18} className="text-paw-dark" />
              <span className="font-bold text-sm text-paw-dark">{username}</span>
              <span className="font-bold text-sm text-paw-dark">{roomCode}</span>
            </div>
            <div className="flex items-center space-x-2 bg-paw-panel px-3 py-1 rounded-full border-2 border-paw-dark/30 shadow-sm">
              <Coins size={18} className="text-paw-dark" />
              <span data-testid="coin-balance" className="font-bold text-sm text-paw-dark">
                {coins}
              </span>
            </div>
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
                uuid={USER_UUID}
                tasks={tasks}
                setTasks={setTasks}
                setCoins={setCoins}
              />
            )}

            {activeTab === 'pet_room' && (
              <RoomUI
                apiBase={API_BASE}
                uuid={USER_UUID}
                username={username}
                roomCode={roomCode}
                inventory={inventory}
                refreshUser={fetchUser}
              />
            )}

            {activeTab === 'store' && (
              <div className="flex flex-col h-full">
                <h2 className="text-2xl font-black text-paw-dark mb-4">Shop</h2>
                <div className="flex-1 bg-paw-base border-2 border-paw-dark rounded-2xl flex items-center justify-center shadow-inner">
                  <span className="font-bold text-paw-dark/50 text-lg">Store items go here</span>
                </div>
              </div>
            )}
          </div>

        </div>
      </div>
    </div>
  );
}