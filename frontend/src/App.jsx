import { useState } from 'react';
import { User, Coins, CheckSquare, Home, Store } from 'lucide-react';
import TaskUI from './TaskUI'; // Pulls in your new file
import RoomUI from './RoomUI';

export default function App() {
  const [activeTab, setActiveTab] = useState('tasks');
  const [coins, setCoins] = useState(320); // Master coin balance

  return (
    <div className="min-h-screen bg-paw-base flex items-center justify-center p-6">
      
      {/* THE MAIN WINDOW */}
      <div className="w-[700px] h-[700px] bg-paw-panel border-2 border-paw-dark rounded-2xl overflow-hidden flex flex-col shadow-xl">
        
        {/* RECTANGLE 1: TOP HEADER BAR */}
        <div className="h-16 border-b-2 border-paw-dark flex items-center justify-between px-6 bg-paw-base/50">
          <span className="font-black text-paw-dark text-xl tracking-wide">Taskling</span>
          
          <div className="flex items-center space-x-4">
            <div className="flex items-center space-x-2 bg-paw-panel px-3 py-1 rounded-full border-2 border-paw-dark/30 shadow-sm">
              <User size={18} className="text-paw-dark" />
              <span className="font-bold text-sm text-paw-dark">mikey</span>
            </div>
            <div className="flex items-center space-x-2 bg-paw-panel px-3 py-1 rounded-full border-2 border-paw-dark/30 shadow-sm">
              <Coins size={18} className="text-paw-dark" />
              {/* Now rendering the live coins variable */}
              <span className="font-bold text-sm text-paw-dark">{coins}</span>
            </div>
          </div>
        </div>

        {/* BOTTOM WRAPPER */}
        <div className="flex flex-1 overflow-hidden">
          
          {/* RECTANGLE 2: LEFT SIDEBAR */}
          <div className="w-48 border-r-2 border-paw-dark p-4 bg-paw-base/30 flex flex-col space-y-3">
            
            <button
              onClick={() => setActiveTab('tasks')}
              className={`flex items-center space-x-3 w-full px-4 py-3 rounded-xl font-bold transition-all ${
                activeTab === 'tasks' ? 'bg-paw-dark text-paw-panel shadow-inner' : 'text-paw-dark hover:bg-paw-dark/10'
              }`}
            >
              <CheckSquare size={20} />
              <span>Tasks</span>
            </button>

            <button
              onClick={() => setActiveTab('pet_room')}
              className={`flex items-center space-x-3 w-full px-4 py-3 rounded-xl font-bold transition-all ${
                activeTab === 'pet_room' ? 'bg-paw-dark text-paw-panel shadow-inner' : 'text-paw-dark hover:bg-paw-dark/10'
              }`}
            >
              <Home size={20} />
              <span>Pet Room</span>
            </button>

            <button
              onClick={() => setActiveTab('store')}
              className={`flex items-center space-x-3 w-full px-4 py-3 rounded-xl font-bold transition-all ${
                activeTab === 'store' ? 'bg-paw-dark text-paw-panel shadow-inner' : 'text-paw-dark hover:bg-paw-dark/10'
              }`}
            >
              <Store size={20} />
              <span>Shop</span>
            </button>

          </div>

          {/* RECTANGLE 3: MAIN CONTENT AREA */}
          <div className="flex-1 p-6 bg-paw-panel overflow-y-auto">
            
            {/* The Traffic Cop at work */}
            {activeTab === 'tasks' && <TaskUI />}
            
            {activeTab === 'pet_room' && <RoomUI />}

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