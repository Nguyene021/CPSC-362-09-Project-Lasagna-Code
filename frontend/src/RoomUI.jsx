import { useState } from 'react';

export default function RoomUI() {
  // State to track if we are in edit mode
  const [isEditing, setIsEditing] = useState(false);
  
  // State to track which tile (col, row) was clicked to open the menu
  const [selectedTile, setSelectedTile] = useState(null);

  return (
    <div className="flex flex-col h-full relative">
      
      {/* ROW 1: Title and Room Code */}
      <div className="flex justify-between items-end mb-3">
        <h2 className="text-3xl font-black text-tama-dark">mikey's Room</h2>
        <div className="bg-tama-base/80 border-2 border-tama-dark/30 px-3 py-1 rounded-xl shadow-sm">
          <span className="font-bold text-tama-dark/70 text-sm mr-2">Room Code:</span>
          <span className="font-black text-tama-dark tracking-wider">A7X9-B2</span>
        </div>
      </div>

      {/* ROW 2: Action Buttons */}
      <div className="flex space-x-3 mb-4">
        {/* The Edit button toggles the isEditing state and resets any open menus */}
        <button 
          onClick={() => {
            setIsEditing(!isEditing);
            setSelectedTile(null); // Close the popup if we cancel editing
          }}
          className={`px-5 py-2 rounded-xl font-bold transition-all shadow-sm flex items-center space-x-2 ${
            isEditing 
              ? 'bg-tama-panel text-tama-dark border-2 border-tama-dark shadow-inner' // Active state
              : 'bg-tama-dark text-tama-panel hover:scale-105' // Default state
          }`}
        >
          <span>{isEditing ? 'Done Editing' : 'Edit'}</span>
        </button>
        
        <button className="bg-tama-panel border-2 border-tama-dark text-tama-dark px-5 py-2 rounded-xl font-bold hover:bg-tama-dark/10 transition-colors shadow-sm flex items-center space-x-2">
          <span>Visit</span>
        </button>
      </div>

      {/* ROW 3: The Pet Room Grid */}
      <div className="flex-1 flex items-center justify-center py-2 relative">
        
        <div className="aspect-square h-full rounded-2xl border-2 border-tama-dark shadow-inner overflow-hidden relative">
          <div className="w-full h-full grid grid-cols-6 grid-rows-6 gap-[2px] bg-tama-dark/60">
            
            {/* The 36 Floor Tiles */}
            {Array.from({ length: 36 }).map((_, i) => {
              const col = (i % 6) + 1;
              const row = Math.floor(i / 6) + 1;

              return (
                <div 
                  key={i} 
                  // If we are editing, clicking sets this tile as the selected one
                  onClick={() => isEditing && setSelectedTile({ col, row })}
                  className={`w-full h-full relative p-1 flex items-center justify-center transition-colors ${
                    isEditing 
                      ? 'cursor-pointer bg-[#c2c2c2] hover:bg-[#a3a3a3] border border-dashed border-tama-dark/40' 
                      : 'bg-room-floor'
                  }`}
                >
                  
                  {/* Hardcoded placeholders for now */}
                  {col === 2 && row === 2 && (
                    <div className="w-full h-full bg-green-700/80 rounded-md border-2 border-tama-dark shadow-sm flex items-center justify-center">
                      <span className="font-bold text-white text-[10px]">Plant</span>
                    </div>
                  )}

                  {col === 4 && row === 3 && (
                    <div className="w-full h-full bg-orange-400 rounded-full border-2 border-tama-dark shadow-md flex items-center justify-center animate-bounce">
                      <span className="font-bold text-white text-[10px]">Pet</span>
                    </div>
                  )}

                </div>
              );
            })}
          </div>
          
          {/* ==========================================
              INVENTORY / PLACEMENT POPUP MODAL
              ========================================== */}
          {selectedTile && (
            <div className="absolute inset-0 bg-tama-dark/40 backdrop-blur-sm flex items-center justify-center z-50">
              <div className="bg-tama-panel border-4 border-tama-dark p-5 rounded-2xl shadow-xl w-48 flex flex-col space-y-3">
                
                <h3 className="font-black text-tama-dark text-center mb-1">
                  Tile ({selectedTile.col}, {selectedTile.row})
                </h3>
                
                <button className="bg-tama-dark text-tama-panel py-2 rounded-xl font-bold hover:scale-105 transition-transform">
                  Place Plant
                </button>
                <button className="bg-tama-dark text-tama-panel py-2 rounded-xl font-bold hover:scale-105 transition-transform">
                  Place Chair
                </button>
                
                <div className="h-[2px] w-full bg-tama-dark/20 my-1"></div>
                
                <button className="border-2 border-tama-dark text-tama-dark py-2 rounded-xl font-bold hover:bg-tama-dark/10 transition-colors">
                  Remove Item
                </button>
                
                <button 
                  onClick={() => setSelectedTile(null)}
                  className="text-tama-dark/70 font-bold text-sm mt-2 hover:text-tama-dark underline"
                >
                  Cancel
                </button>
                
              </div>
            </div>
          )}

        </div>
      </div>
    </div>
  );
}