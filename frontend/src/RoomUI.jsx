import { useState, useEffect } from 'react';

const ITEM_SCALES = {
  pet_bowl: 'scale-[0.85]',
  table: 'scale-[0.8]',
  plant: 'scale-[0.75]',
  lamp: 'scale-[0.95]',
  bed: 'scale-105',
  bookshelf: 'scale-105',
  dresser: 'scale-105',
  rug: 'scale-[1.25]',
};

const FOOD_COST = 70;
const FOOD_HUNGER_INCREASE = 10;
const MAX_HUNGER = 100;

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
  pet,
  currency = 0,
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
  const [furnitureImgErrors, setFurnitureImgErrors] = useState({});

  // Pet Stats & Feed Modal state
  const [showPetModal, setShowPetModal] = useState(false);
  const [petModalMode, setPetModalMode] = useState('stats'); // 'stats' | 'feed'
  const [feedAmount, setFeedAmount] = useState(1);
  const [feedLoading, setFeedLoading] = useState(false);
  const [feedError, setFeedError] = useState('');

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

  const currentHunger = isVisiting
    ? visitingRoom.pet?.currentHunger ?? 100
    : pet?.currentHunger ?? 100;

  const hungerPercent = Math.max(0, Math.min(MAX_HUNGER, currentHunger));
  const hungerBarColor =
    hungerPercent > 50
      ? 'bg-emerald-500'
      : hungerPercent > 25
      ? 'bg-amber-400'
      : 'bg-red-500';

  const maxFoodNeeded = Math.max(
    1,
    Math.ceil((MAX_HUNGER - hungerPercent) / FOOD_HUNGER_INCREASE)
  );
  const totalFeedCost = feedAmount * FOOD_COST;
  const projectedHunger = Math.min(
    MAX_HUNGER,
    hungerPercent + feedAmount * FOOD_HUNGER_INCREASE
  );

  const totalOwned = inventory?.total_owned || {};
  const originalPlaced = inventory?.placed_furniture || {};
  const viewedPlaced = isVisiting
    ? visitingRoom.placed_furniture || {}
    : originalPlaced;

  const activePlaced =
    !isVisiting && isEditing && draftPlaced ? draftPlaced : viewedPlaced;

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
    setShowPetModal(false);
    setRoomError('');

    if (!isEditing) {
      setDraftPlaced(structuredClone(originalPlaced));
      setPetTile(null);
      setIsEditing(true);
      return;
    }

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

  const handleOpenPetModal = () => {
    if (isEditing || isVisiting) return;
    setPetModalMode('stats');
    setFeedAmount(1);
    setFeedError('');
    setShowPetModal(true);
  };

  const handleFeedAmountChange = (val) => {
    const parsed = parseInt(val, 10);
    if (Number.isNaN(parsed)) {
      setFeedAmount(1);
      return;
    }
    setFeedAmount(Math.max(1, Math.min(maxFoodNeeded, parsed)));
  };

  const handleFeedPet = async () => {
    if (totalFeedCost > currency) {
      setFeedError('Not enough coins.');
      return;
    }

    setFeedLoading(true);
    setFeedError('');
    try {
      const res = await fetch(`${apiBase}/pet/feed`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ uuid, amount: feedAmount }),
      });
      const data = await res.json();

      if (data.success) {
        await refreshUser();
        setFeedAmount(1);
        setPetModalMode('stats');
      } else {
        setFeedError(data.error || 'Failed to feed pet.');
      }
    } catch (err) {
      setFeedError('Network error feeding pet.');
    } finally {
      setFeedLoading(false);
    }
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
        setShowPetModal(false);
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
      {/* ROW 1: Title, Room Code, and Hunger Bar */}
      <div className="flex justify-between items-start mb-3">
        <div className="flex items-center space-x-2">
          <h2 className="text-3xl font-black text-paw-dark">
            {displayedUsername}'s Room
          </h2>
          {isVisiting && (
            <span className="bg-amber-300 border-2 border-paw-dark text-paw-dark text-xs font-black px-2 py-0.5 rounded-lg">
              Visiting
            </span>
          )}
        </div>

        <div className="flex flex-col items-end space-y-1.5">
          <div className="bg-paw-base/80 border-2 border-paw-dark/30 px-3 py-1 rounded-xl shadow-sm">
            <span className="font-bold text-paw-dark/70 text-sm mr-2">
              Room Code:
            </span>
            <span className="font-black text-paw-dark tracking-wider">
              {displayedRoomCode}
            </span>
          </div>

          {/* HUNGER BAR */}
          <div
            onClick={handleOpenPetModal}
            className={`w-44 bg-paw-base/80 border-2 border-paw-dark/30 px-2.5 py-1 rounded-xl shadow-sm ${
              !isEditing && !isVisiting ? 'cursor-pointer hover:border-paw-dark/60' : ''
            }`}
          >
            <div className="flex justify-between items-center text-[11px] font-bold text-paw-dark mb-0.5">
              <span>Hunger</span>
              <span>{hungerPercent}/{MAX_HUNGER}</span>
            </div>
            <div className="w-full h-2 bg-paw-dark/15 rounded-full overflow-hidden">
              <div
                className={`h-full transition-all duration-300 ${hungerBarColor}`}
                style={{ width: `${hungerPercent}%` }}
              />
            </div>
          </div>
        </div>
      </div>

      {/* ROW 2: Action Buttons */}
      <div className="flex items-center space-x-3 mb-4">
        {isVisiting ? (
          <>
            <button
              data-testid="leave-visit-btn"
              onClick={handleLeaveVisit}
              className="bg-paw-dark text-paw-panel px-5 py-2 rounded-xl font-bold hover:scale-105 transition-all shadow-sm"
            >
              Back to My Room
            </button>
            <button
              data-testid="room-visit-btn"
              onClick={handleOpenVisitModal}
              className="bg-paw-panel border-2 border-paw-dark text-paw-dark px-5 py-2 rounded-xl font-bold hover:bg-paw-dark/10 transition-colors shadow-sm"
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
                  ? 'bg-paw-panel text-paw-dark border-2 border-paw-dark shadow-inner'
                  : 'bg-paw-dark text-paw-panel hover:scale-105'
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
                className="bg-paw-panel border-2 border-paw-dark/50 text-paw-dark px-4 py-2 rounded-xl font-bold hover:bg-paw-dark/10 transition-colors shadow-sm"
              >
                Cancel
              </button>
            ) : (
              <button
                data-testid="room-visit-btn"
                onClick={handleOpenVisitModal}
                className="bg-paw-panel border-2 border-paw-dark text-paw-dark px-5 py-2 rounded-xl font-bold hover:bg-paw-dark/10 transition-colors shadow-sm flex items-center space-x-2"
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
      <div className="flex-1 min-h-0 flex items-center justify-center py-2 relative">
        <div className="h-full aspect-square max-w-full mx-auto rounded-2xl border-2 border-paw-dark shadow-inner overflow-hidden relative flex flex-col">          {/* TOP WALL STRIP */}
          <div className="h-5 w-full bg-paw-dark/35 border-b border-paw-dark/60 shrink-0" />

          {/* 6x6 FLOOR GRID */}
          <div
            className={`flex-1 min-h-0 w-full grid grid-cols-6 grid-rows-6 gap-[1px] ${
              isEditing && !isVisiting ? 'bg-paw-dark/50' : 'bg-paw-dark/35'
            }`}
          >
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
                  className={`w-full h-full relative px-2 pt-2 pb-1 flex items-center justify-center transition-colors ${
                    isEditing && !isVisiting
                      ? 'cursor-pointer bg-[#c2c2c2] hover:bg-[#a3a3a3] border border-dashed border-paw-dark/40'
                      : 'bg-room-floor'
                  }`}
                >
                  {itemHere && (
                    <div
                      data-testid={`furniture-${itemHere}-${col}-${row}`}
                      className="w-full h-full flex items-center justify-center pointer-events-none"
                    >
                      {!furnitureImgErrors[itemHere] ? (
                        <img
                          src={`/sprites/${itemHere.toLowerCase()}.png`}
                          alt={itemHere}
                          onError={() =>
                            setFurnitureImgErrors((prev) => ({
                              ...prev,
                              [itemHere]: true,
                            }))
                          }
                          className={`w-full h-full object-contain drop-shadow-sm ${
                            itemHere.toLowerCase() === 'rug'
                              ? 'object-center'
                              : 'object-bottom origin-bottom'
                          } ${ITEM_SCALES[itemHere.toLowerCase()] || ''}`}
                        />
                      ) : (
                        <div className="w-full h-full bg-green-700/80 rounded-md border-2 border-paw-dark shadow-sm flex items-center justify-center">
                          <span className="font-bold text-white text-[10px] capitalize">
                            {itemHere}
                          </span>
                        </div>
                      )}
                    </div>
                  )}

                  {isPetHere && (
                    <div
                      data-testid="room-pet"
                      onClick={handleOpenPetModal}
                      title={!isVisiting ? 'Click to view pet stats & feed' : undefined}
                      className={`w-full h-full flex items-center justify-center ${
                        !isVisiting
                          ? 'cursor-pointer hover:scale-110 transition-transform'
                          : 'pointer-events-none'
                      }`}
                    >
                      {!petImgError ? (
                        <img
                          src="/sprites/pet.png"
                          alt="Pet"
                          onError={() => setPetImgError(true)}
                          className="w-full h-full object-contain object-bottom drop-shadow-sm"
                        />
                      ) : (
                        <div className="w-full h-full bg-amber-400/90 rounded-full border-2 border-paw-dark shadow-sm flex items-center justify-center">
                          <span className="font-black text-paw-dark text-[10px]">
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

          {/* PET STATS & FEED MODAL */}
          {showPetModal && !isVisiting && (
            <div className="absolute inset-0 bg-paw-dark/40 backdrop-blur-sm flex items-center justify-center z-50">
              <div className="bg-paw-panel border-4 border-paw-dark p-5 rounded-2xl shadow-xl w-72 flex flex-col space-y-3">
                <div className="flex items-center space-x-3">
                  <div className="w-12 h-12 rounded-xl bg-paw-base border-2 border-paw-dark/30 p-1.5 flex items-center justify-center shrink-0">
                    <img
                      src="/sprites/pet.png"
                      alt="Pet"
                      className="w-full h-full object-contain"
                    />
                  </div>
                  <div>
                    <h3 className="font-black text-paw-dark text-lg leading-tight">
                      {petModalMode === 'stats' ? 'Pet Stats' : 'Feed Pet'}
                    </h3>
                    <p className="text-xs font-bold text-paw-dark/60">
                      {FOOD_COST} coins = +{FOOD_HUNGER_INCREASE} hunger
                    </p>
                  </div>
                </div>

                {petModalMode === 'stats' ? (
                  <>
                    <div className="bg-paw-base/70 border-2 border-paw-dark/20 rounded-xl p-3">
                      <div className="flex justify-between text-xs font-black text-paw-dark mb-1">
                        <span>Hunger</span>
                        <span>
                          {hungerPercent} / {MAX_HUNGER}
                        </span>
                      </div>
                      <div className="w-full h-3 bg-paw-dark/15 rounded-full overflow-hidden">
                        <div
                          className={`h-full transition-all duration-300 ${hungerBarColor}`}
                          style={{ width: `${hungerPercent}%` }}
                        />
                      </div>
                    </div>

                    <button
                      data-testid="open-feed-btn"
                      disabled={hungerPercent >= MAX_HUNGER}
                      onClick={() => {
                        setFeedAmount(1);
                        setFeedError('');
                        setPetModalMode('feed');
                      }}
                      className={`py-2 rounded-xl font-bold text-sm transition-transform ${
                        hungerPercent >= MAX_HUNGER
                          ? 'bg-paw-dark/30 text-paw-panel/70 cursor-not-allowed'
                          : 'bg-paw-dark text-paw-panel hover:scale-105'
                      }`}
                    >
                      {hungerPercent >= MAX_HUNGER ? 'Pet is Full!' : 'Feed Pet'}
                    </button>

                    <button
                      onClick={() => setShowPetModal(false)}
                      className="text-paw-dark/70 font-bold text-sm hover:text-paw-dark underline"
                    >
                      Close
                    </button>
                  </>
                ) : (
                  <>
                    <div className="bg-paw-base/70 border-2 border-paw-dark/20 rounded-xl p-3 space-y-2.5">
                      <div className="flex justify-between items-center">
                        <span className="text-xs font-bold text-paw-dark">
                          Food Amount
                        </span>
                        <input
                          type="number"
                          min={1}
                          max={maxFoodNeeded}
                          value={feedAmount}
                          onChange={(e) => handleFeedAmountChange(e.target.value)}
                          className="w-16 px-2 py-1 rounded-lg border-2 border-paw-dark bg-white text-paw-dark font-black text-sm text-center focus:outline-none"
                        />
                      </div>

                      <input
                        type="range"
                        min={1}
                        max={maxFoodNeeded}
                        value={feedAmount}
                        onChange={(e) => handleFeedAmountChange(e.target.value)}
                        className="w-full accent-paw-dark cursor-pointer"
                      />

                      <div className="flex justify-between text-xs font-bold text-paw-dark/80 pt-1 border-t border-paw-dark/15">
                        <span>Hunger: {hungerPercent} → {projectedHunger}</span>
                        <span>Cost: {totalFeedCost}</span>
                      </div>
                    </div>

                    {feedError && (
                      <span className="text-xs font-bold text-red-600 text-center">
                        {feedError}
                      </span>
                    )}

                    <button
                      data-testid="confirm-feed-btn"
                      disabled={feedLoading || totalFeedCost > currency}
                      onClick={handleFeedPet}
                      className={`py-2 rounded-xl font-bold text-sm transition-transform ${
                        feedLoading || totalFeedCost > currency
                          ? 'bg-paw-dark/30 text-paw-panel/70 cursor-not-allowed'
                          : 'bg-paw-dark text-paw-panel hover:scale-105'
                      }`}
                    >
                      {feedLoading
                        ? 'Feeding...'
                        : totalFeedCost > currency
                        ? 'Not Enough Coins'
                        : `Buy & Feed (${totalFeedCost} coins)`}
                    </button>

                    <button
                      onClick={() => {
                        setFeedError('');
                        setPetModalMode('stats');
                      }}
                      className="text-paw-dark/70 font-bold text-sm hover:text-paw-dark underline"
                    >
                      Back
                    </button>
                  </>
                )}
              </div>
            </div>
          )}

          {/* INVENTORY / PLACEMENT POPUP MODAL */}
          {selectedTile && !isVisiting && (
            <div className="absolute inset-0 bg-paw-dark/40 backdrop-blur-sm flex items-center justify-center z-50">
              <div className="bg-paw-panel border-4 border-paw-dark p-5 rounded-2xl shadow-xl w-52 max-h-[85%] overflow-y-auto flex flex-col space-y-2">
                <h3 className="font-black text-paw-dark text-center mb-1">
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
                            ? 'bg-paw-dark/30 text-paw-panel/70 cursor-not-allowed'
                            : 'bg-paw-dark text-paw-panel hover:scale-105'
                        }`}
                      >
                        Place {itemName} ({remaining} left)
                      </button>
                    );
                  })}

                <div className="h-[2px] w-full bg-paw-dark/20 my-1"></div>

                {getItemAt(selectedTile.col, selectedTile.row) && (
                  <button
                    data-testid="remove-item-btn"
                    onClick={handleRemoveItem}
                    className="border-2 border-paw-dark text-paw-dark py-1.5 rounded-xl font-bold text-sm hover:bg-paw-dark/10 transition-colors"
                  >
                    Remove Item
                  </button>
                )}

                <button
                  onClick={() => setSelectedTile(null)}
                  className="text-paw-dark/70 font-bold text-sm mt-1 hover:text-paw-dark underline"
                >
                  Cancel
                </button>
              </div>
            </div>
          )}

          {/* VISIT FRIEND'S ROOM MODAL */}
          {showVisitModal && (
            <div className="absolute inset-0 bg-paw-dark/40 backdrop-blur-sm flex items-center justify-center z-50">
              <form
                onSubmit={handleVisitSubmit}
                className="bg-paw-panel border-4 border-paw-dark p-5 rounded-2xl shadow-xl w-64 flex flex-col space-y-3"
              >
                <h3 className="font-black text-paw-dark text-center text-lg">
                  Visit a Friend
                </h3>

                <input
                  type="text"
                  data-testid="visit-code-input"
                  value={visitCodeInput}
                  onChange={(e) => setVisitCodeInput(e.target.value)}
                  placeholder="Enter Room Code (e.g. DEMO01)"
                  autoFocus
                  className="w-full px-3 py-2 rounded-xl border-2 border-paw-dark bg-white text-paw-dark font-bold text-sm uppercase tracking-wider focus:outline-none"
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
                  className="bg-paw-dark text-paw-panel py-2 rounded-xl font-bold text-sm hover:scale-105 transition-transform disabled:opacity-50"
                >
                  {visitLoading ? 'Searching...' : 'Visit Room'}
                </button>

                <button
                  type="button"
                  onClick={() => setShowVisitModal(false)}
                  className="text-paw-dark/70 font-bold text-sm hover:text-paw-dark underline"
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