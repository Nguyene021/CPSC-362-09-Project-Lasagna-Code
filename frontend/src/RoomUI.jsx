import { useState, useEffect } from 'react';

function pickRandomPetTile(placedFurniture = {}) {
  const occupied = new Set();
  for (const coords of Object.values(placedFurniture)) {
    for (const { x, y } of coords) {
      occupied.add(`${x},${y}`);
    }
  }

  const freeTiles = [];
  for (let x = 1; x <= 6; x++) {
    for (let y = 1; y <= 6; y++) {
      if (!occupied.has(`${x},${y}`)) {
        freeTiles.push({ x, y });
      }
    }
  }

  if (freeTiles.length === 0) return null;
  return freeTiles[Math.floor(Math.random() * freeTiles.length)];
}

export default function RoomUI({
  apiBase,
  uuid,
  username,
  roomCode,
  inventory,
  refreshUser,
}) {
  const [isEditing, setIsEditing] = useState(false);
  const [draftPlaced, setDraftPlaced] = useState(null);
  const [selectedTile, setSelectedTile] = useState(null);
  const [roomError, setRoomError] = useState('');
  const [saving, setSaving] = useState(false);
  const [petTile, setPetTile] = useState(() =>
    inventory ? pickRandomPetTile(inventory.placed_furniture) : null
  );
  const [petImgError, setPetImgError] = useState(false);

  // Visit Friend's Room state
  const [visitingRoom, setVisitingRoom] = useState(null);
  const [showVisitModal, setShowVisitModal] = useState(false);
  const [visitCodeInput, setVisitCodeInput] = useState('');
  const [visitError, setVisitError] = useState('');
  const [visitLoading, setVisitLoading] = useState(false);

  const isVisiting = Boolean(visitingRoom);
  const displayedUsername = isVisiting
    ? visitingRoom.username
    : username || 'mikey';
  const displayedRoomCode = isVisiting
    ? visitingRoom.room_code
    : roomCode || '------';

  const totalOwned = inventory?.total_owned || {};
  const originalPlaced = inventory?.placed_furniture || {};
  const viewedPlaced = isVisiting
    ? visitingRoom.placed_furniture || {}
    : originalPlaced;

  // Show local draft while editing own room, otherwise show viewed room state
  const activePlaced =
    !isVisiting && isEditing && draftPlaced ? draftPlaced : viewedPlaced;

  // Safety net for initial data load or if a tile gets occupied externally
  const placedKey = JSON.stringify(viewedPlaced);
  useEffect(() => {
    if (!inventory || isEditing) return;
    const placed = JSON.parse(placedKey);

    setPetTile((prev) => {
      if (prev) {
        const isOccupied = Object.values(placed).some((coords) =>
          coords.some((c) => c.x === prev.x && c.y === prev.y)
        );
        if (!isOccupied) return prev;
      }
      return pickRandomPetTile(placed);
    });
  }, [inventory, isEditing, placedKey]);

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
    if (isVisiting) return;
    setSelectedTile(null);
    setRoomError('');

    // Entering edit mode: remove the pet completely
    if (!isEditing) {
      setDraftPlaced(structuredClone(originalPlaced));
      setPetTile(null);
      setIsEditing(true);
      return;
    }

    // Exiting edit mode ("Done Editing"): send one batched API call
    const editData = computeDiff();
    const hasChanges =
      Object.keys(editData.removed).length > 0 ||
      Object.keys(editData.placed).length > 0;

    if (!hasChanges) {
      setPetTile(pickRandomPetTile(originalPlaced));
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
        const nextPlaced = data.placed_furniture || draftPlaced;
        await refreshUser();
        setPetTile(pickRandomPetTile(nextPlaced));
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
    setPetTile(pickRandomPetTile(originalPlaced));
    setIsEditing(false);
    setDraftPlaced(null);
    setSelectedTile(null);
    setRoomError('');
  };

  const handlePlaceItem = (itemName) => {
    const owned = totalOwned[itemName] || 0;
    const placedCount = (activePlaced[itemName] || []).length;
    if (owned - placedCount <= 0) return;
    if (getItemAt(selectedTile.col, selectedTile.row)) return;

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

  const handleOpenVisitModal = () => {
    setVisitCodeInput('');
    setVisitError('');
    setShowVisitModal(true);
  };

  const handleVisitSubmit = async (e) => {
    e.preventDefault();
    const code = visitCodeInput.trim().toUpperCase();
    if (!code) {
      setVisitError('Enter a room code.');
      return;
    }
    if (roomCode && code === roomCode.trim().toUpperCase()) {
      setVisitError("That's your own room code!");
      return;
    }

    setVisitLoading(true);
    setVisitError('');
    try {
      const res = await fetch(
        `${apiBase}/room/visit/${encodeURIComponent(code)}`
      );
      const data = await res.json();

      if (data.success && data.room) {
        setPetTile(pickRandomPetTile(data.room.placed_furniture || {}));
        setVisitingRoom(data.room);
        setShowVisitModal(false);
        setVisitCodeInput('');
      } else {
        setVisitError(data.error || 'Room not found.');
      }
    } catch (err) {
      setVisitError('Network error finding room.');
    } finally {
      setVisitLoading(false);
    }
  };

  const handleLeaveVisit = () => {
    setPetTile(pickRandomPetTile(originalPlaced));
    setVisitingRoom(null);
    setRoomError('');
  };

  return (
    <div className="flex flex-col h-full relative">
      {/* ROW 1: Title and Room Code */}
      <div className="flex justify-between items-end mb-3">
        <div className="flex items-center space-x-2">
          <h2 className="text-3xl font-black text-tama-dark">
            {displayedUsername}'s Room
          </h2>
          {isVisiting && (
            <span className="bg-amber-300 border-2 border-tama-dark text-tama-dark text-xs font-black px-2 py-0.5 rounded-lg">
              Visiting
            </span>
          )}
        </div>
        <div className="bg-tama-base/80 border-2 border-tama-dark/30 px-3 py-1 rounded-xl shadow-sm">
          <span className="font-bold text-tama-dark/70 text-sm mr-2">
            Room Code:
          </span>
          <span className="font-black text-tama-dark tracking-wider">
            {displayedRoomCode}
          </span>
        </div>
      </div>

      {/* ROW 2: Action Buttons */}
      <div className="flex items-center space-x-3 mb-4">
        {isVisiting ? (
          <>
            <button
              data-testid="leave-visit-btn"
              onClick={handleLeaveVisit}
              className="bg-tama-dark text-tama-panel px-5 py-2 rounded-xl font-bold hover:scale-105 transition-all shadow-sm"
            >
              Back to My Room
            </button>
            <button
              data-testid="room-visit-btn"
              onClick={handleOpenVisitModal}
              className="bg-tama-panel border-2 border-tama-dark text-tama-dark px-5 py-2 rounded-xl font-bold hover:bg-tama-dark/10 transition-colors shadow-sm"
            >
              Visit Another
            </button>
          </>
        ) : (
          <>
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
              <span>
                {saving ? 'Saving...' : isEditing ? 'Done Editing' : 'Edit'}
              </span>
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
              <button
                data-testid="room-visit-btn"
                onClick={handleOpenVisitModal}
                className="bg-tama-panel border-2 border-tama-dark text-tama-dark px-5 py-2 rounded-xl font-bold hover:bg-tama-dark/10 transition-colors shadow-sm flex items-center space-x-2"
              >
                <span>Visit</span>
              </button>
            )}
          </>
        )}

        {roomError && (
          <span
            data-testid="room-error"
            className="text-xs font-bold text-red-600"
          >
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
              const isPetHere =
                !isEditing &&
                !itemHere &&
                petTile &&
                petTile.x === col &&
                petTile.y === row;

              return (
                <div
                  key={i}
                  data-testid={`tile-${col}-${row}`}
                  onClick={() => {
                    if (isEditing && !isVisiting) {
                      setRoomError('');
                      setSelectedTile({ col, row });
                    }
                  }}
                  className={`w-full h-full relative p-1 flex items-center justify-center transition-colors ${
                    isEditing && !isVisiting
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

                  {isPetHere && (
                    <div
                      data-testid="room-pet"
                      className="w-full h-full flex items-center justify-center pointer-events-none"
                    >
                      {!petImgError ? (
                        <img
                          src="/sprites/pet.png"
                          alt="Pet"
                          onError={() => setPetImgError(true)}
                          className="w-full h-full object-contain"
                        />
                      ) : (
                        <div className="w-full h-full bg-amber-400/90 rounded-full border-2 border-tama-dark shadow-sm flex items-center justify-center">
                          <span className="font-black text-tama-dark text-[10px]">
                            Pet
                          </span>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              );
            })}
          </div>

          {/* INVENTORY / PLACEMENT POPUP MODAL */}
          {selectedTile && !isVisiting && (
            <div className="absolute inset-0 bg-tama-dark/40 backdrop-blur-sm flex items-center justify-center z-50">
              <div className="bg-tama-panel border-4 border-tama-dark p-5 rounded-2xl shadow-xl w-52 flex flex-col space-y-2">
                <h3 className="font-black text-tama-dark text-center mb-1">
                  Tile ({selectedTile.col}, {selectedTile.row})
                </h3>

                {!getItemAt(selectedTile.col, selectedTile.row) &&
                  Object.entries(totalOwned).map(([itemName, count]) => {
                    const placedCount = (activePlaced[itemName] || []).length;
                    const remaining = count - placedCount;
                    const disabled = remaining <= 0;
                    return (
                      <button
                        key={itemName}
                        data-testid={`place-${itemName}`}
                        disabled={disabled}
                        onClick={() => handlePlaceItem(itemName)}
                        className={`py-1.5 rounded-xl font-bold text-sm transition-transform capitalize ${
                          disabled
                            ? 'bg-tama-dark/30 text-tama-panel/70 cursor-not-allowed'
                            : 'bg-tama-dark text-tama-panel hover:scale-105'
                        }`}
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

          {/* VISIT FRIEND'S ROOM MODAL */}
          {showVisitModal && (
            <div className="absolute inset-0 bg-tama-dark/40 backdrop-blur-sm flex items-center justify-center z-50">
              <form
                onSubmit={handleVisitSubmit}
                className="bg-tama-panel border-4 border-tama-dark p-5 rounded-2xl shadow-xl w-64 flex flex-col space-y-3"
              >
                <h3 className="font-black text-tama-dark text-center text-lg">
                  Visit a Friend
                </h3>

                <input
                  type="text"
                  data-testid="visit-code-input"
                  value={visitCodeInput}
                  onChange={(e) => setVisitCodeInput(e.target.value)}
                  placeholder="Enter Room Code (e.g. DEMO01)"
                  autoFocus
                  className="w-full px-3 py-2 rounded-xl border-2 border-tama-dark bg-white text-tama-dark font-bold text-sm uppercase tracking-wider focus:outline-none"
                />

                {visitError && (
                  <span
                    data-testid="visit-error"
                    className="text-xs font-bold text-red-600 text-center"
                  >
                    {visitError}
                  </span>
                )}

                <button
                  type="submit"
                  data-testid="visit-submit-btn"
                  disabled={visitLoading}
                  className="bg-tama-dark text-tama-panel py-2 rounded-xl font-bold text-sm hover:scale-105 transition-transform disabled:opacity-50"
                >
                  {visitLoading ? 'Searching...' : 'Visit Room'}
                </button>

                <button
                  type="button"
                  onClick={() => setShowVisitModal(false)}
                  className="text-tama-dark/70 font-bold text-sm hover:text-tama-dark underline"
                >
                  Cancel
                </button>
              </form>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}