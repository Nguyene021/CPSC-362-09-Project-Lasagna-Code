import { useState } from 'react';

export default function RoomUI({ apiBase, uuid, inventory, refreshUser }) {
  const [isEditing, setIsEditing] = useState(false);
  const [draftPlaced, setDraftPlaced] = useState(null);
  const [selectedTile, setSelectedTile] = useState(null);
  const [roomError, setRoomError] = useState('');
  const [saving, setSaving] = useState(false);

  const totalOwned = inventory?.total_owned || {};
  const originalPlaced = inventory?.placed_furniture || {};
  // Show local draft while editing, otherwise show saved MongoDB state
  const activePlaced = isEditing && draftPlaced ? draftPlaced : originalPlaced;

  const getItemAt = (col, row) => {
    for (const [itemName, coords] of Object.entries(activePlaced)) {
      if (coords.some((c) => c.x === col && c.y === row)) {
        return itemName;
      }
    }
    return null;
  };

  // Compute only what actually changed between originalPlaced and draftPlaced
  const computeDiff = () => {
    const removed = {};
    const placed = {};
    const allItems = new Set([
      ...Object.keys(originalPlaced),
      ...Object.keys(draftPlaced || {}),
    ]);

    for (const item of allItems) {
      const origCoords = originalPlaced[item] || [];
      const draftCoords = (draftPlaced && draftPlaced[item]) || [];

      const removedCoords = origCoords.filter(
        (oc) => !draftCoords.some((dc) => dc.x === oc.x && dc.y === oc.y)
      );
      const placedCoords = draftCoords.filter(
        (dc) => !origCoords.some((oc) => oc.x === dc.x && oc.y === dc.y)
      );

      if (removedCoords.length > 0) removed[item] = removedCoords;
      if (placedCoords.length > 0) placed[item] = placedCoords;
    }

    return { removed, placed };
  };

  const handleToggleEdit = async () => {
    setSelectedTile(null);
    setRoomError('');

    // Entering edit mode: clone current layout into local draft
    if (!isEditing) {
      setDraftPlaced(structuredClone(originalPlaced));
      setIsEditing(true);
      return;
    }

    // Exiting edit mode ("Done Editing"): send one batched API call
    const editData = computeDiff();
    const hasChanges =
      Object.keys(editData.removed).length > 0 ||
      Object.keys(editData.placed).length > 0;

    if (!hasChanges) {
      setIsEditing(false);
      setDraftPlaced(null);
      return;
    }

    setSaving(true);
    try {
      const res = await fetch(`${apiBase}/room/update`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ uuid, edit_data: editData }),
      });
      const data = await res.json();

      if (data.success) {
        await refreshUser();
        setIsEditing(false);
        setDraftPlaced(null);
      } else {
        setRoomError(data.error || 'Invalid room edit');
      }
    } catch (err) {
      setRoomError('Network error saving room');
    } finally {
      setSaving(false);
    }
  };

  const handleCancelEdit = () => {
    setIsEditing(false);
    setDraftPlaced(null);
    setSelectedTile(null);
    setRoomError('');
  };

  const handlePlaceItem = (itemName) => {
    setDraftPlaced((prev) => {
      const next = structuredClone(prev);
      if (!next[itemName]) next[itemName] = [];
      next[itemName].push({ x: selectedTile.col, y: selectedTile.row });
      return next;
    });
    setSelectedTile(null);
  };

  const handleRemoveItem = () => {
    const existingItem = getItemAt(selectedTile.col, selectedTile.row);
    if (!existingItem) return;

    setDraftPlaced((prev) => {
      const next = structuredClone(prev);
      next[existingItem] = (next[existingItem] || []).filter(
        (c) => !(c.x === selectedTile.col && c.y === selectedTile.row)
      );
      if (next[existingItem].length === 0) delete next[existingItem];
      return next;
    });
    setSelectedTile(null);
  };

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
      <div className="flex items-center space-x-3 mb-4">
        <button
          data-testid="room-edit-btn"
          disabled={saving}
          onClick={handleToggleEdit}
          className={`px-5 py-2 rounded-xl font-bold transition-all shadow-sm flex items-center space-x-2 ${
            isEditing
              ? 'bg-tama-panel text-tama-dark border-2 border-tama-dark shadow-inner'
              : 'bg-tama-dark text-tama-panel hover:scale-105'
          }`}
        >
          <span>{saving ? 'Saving...' : isEditing ? 'Done Editing' : 'Edit'}</span>
        </button>

        {isEditing ? (
          <button
            data-testid="room-cancel-btn"
            onClick={handleCancelEdit}
            className="bg-tama-panel border-2 border-tama-dark/50 text-tama-dark px-4 py-2 rounded-xl font-bold hover:bg-tama-dark/10 transition-colors shadow-sm"
          >
            Cancel
          </button>
        ) : (
          <button className="bg-tama-panel border-2 border-tama-dark text-tama-dark px-5 py-2 rounded-xl font-bold hover:bg-tama-dark/10 transition-colors shadow-sm flex items-center space-x-2">
            <span>Visit</span>
          </button>
        )}

        {roomError && (
          <span data-testid="room-error" className="text-xs font-bold text-red-600">
            {roomError}
          </span>
        )}
      </div>

      {/* ROW 3: The Pet Room Grid */}
      <div className="flex-1 flex items-center justify-center py-2 relative">
        <div className="aspect-square h-full rounded-2xl border-2 border-tama-dark shadow-inner overflow-hidden relative">
          <div className="w-full h-full grid grid-cols-6 grid-rows-6 gap-[2px] bg-tama-dark/60">
            {Array.from({ length: 36 }).map((_, i) => {
              const col = (i % 6) + 1;
              const row = Math.floor(i / 6) + 1;
              const itemHere = getItemAt(col, row);

              return (
                <div
                  key={i}
                  data-testid={`tile-${col}-${row}`}
                  onClick={() => {
                    if (isEditing) {
                      setRoomError('');
                      setSelectedTile({ col, row });
                    }
                  }}
                  className={`w-full h-full relative p-1 flex items-center justify-center transition-colors ${
                    isEditing
                      ? 'cursor-pointer bg-[#c2c2c2] hover:bg-[#a3a3a3] border border-dashed border-tama-dark/40'
                      : 'bg-room-floor'
                  }`}
                >
                  {itemHere && (
                    <div
                      data-testid={`furniture-${itemHere}-${col}-${row}`}
                      className="w-full h-full bg-green-700/80 rounded-md border-2 border-tama-dark shadow-sm flex items-center justify-center"
                    >
                      <span className="font-bold text-white text-[10px] capitalize">
                        {itemHere}
                      </span>
                    </div>
                  )}
                </div>
              );
            })}
          </div>

          {/* INVENTORY / PLACEMENT POPUP MODAL */}
          {selectedTile && (
            <div className="absolute inset-0 bg-tama-dark/40 backdrop-blur-sm flex items-center justify-center z-50">
              <div className="bg-tama-panel border-4 border-tama-dark p-5 rounded-2xl shadow-xl w-52 flex flex-col space-y-2">
                <h3 className="font-black text-tama-dark text-center mb-1">
                  Tile ({selectedTile.col}, {selectedTile.row})
                </h3>

                {Object.entries(totalOwned).map(([itemName, count]) => {
                  const placedCount = (activePlaced[itemName] || []).length;
                  const remaining = count - placedCount;
                  return (
                    <button
                      key={itemName}
                      data-testid={`place-${itemName}`}
                      onClick={() => handlePlaceItem(itemName)}
                      className="bg-tama-dark text-tama-panel py-1.5 rounded-xl font-bold text-sm hover:scale-105 transition-transform capitalize"
                    >
                      Place {itemName} ({remaining} left)
                    </button>
                  );
                })}

                <div className="h-[2px] w-full bg-tama-dark/20 my-1"></div>

                {getItemAt(selectedTile.col, selectedTile.row) && (
                  <button
                    data-testid="remove-item-btn"
                    onClick={handleRemoveItem}
                    className="border-2 border-tama-dark text-tama-dark py-1.5 rounded-xl font-bold text-sm hover:bg-tama-dark/10 transition-colors"
                  >
                    Remove Item
                  </button>
                )}

                <button
                  onClick={() => setSelectedTile(null)}
                  className="text-tama-dark/70 font-bold text-sm mt-1 hover:text-tama-dark underline"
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