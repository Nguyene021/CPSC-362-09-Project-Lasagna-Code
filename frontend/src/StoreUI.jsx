import { useState, useEffect } from 'react';
import { Coins } from 'lucide-react';

const MAX_BUY = 99;

export default function StoreUI({
  apiBase,
  uuid,
  coins,
  setCoins,
  inventory,
  setInventory,
}) {
  const [items, setItems] = useState({});
  const [loading, setLoading] = useState(true);
  const [selectedItem, setSelectedItem] = useState(null);
  const [quantity, setQuantity] = useState(1);
  const [buying, setBuying] = useState(false);
  const [statusMsg, setStatusMsg] = useState({ type: '', text: '' });
  const [imgErrors, setImgErrors] = useState({});

  useEffect(() => {
    const fetchShop = async () => {
      try {
        const res = await fetch(`${apiBase}/shop/items`);
        const data = await res.json();
        if (data.success && data.items) {
          setItems(data.items);
        } else {
          setStatusMsg({ type: 'error', text: 'Failed to load shop items.' });
        }
      } catch (err) {
        setStatusMsg({ type: 'error', text: 'Network error loading shop.' });
      } finally {
        setLoading(false);
      }
    };

    fetchShop();
  }, [apiBase]);

  const openBuyModal = (id, item) => {
    setStatusMsg({ type: '', text: '' });
    setSelectedItem({ id, ...item });
    setQuantity(1);
  };

  const closeBuyModal = () => {
    if (buying) return;
    setSelectedItem(null);
    setQuantity(1);
  };

  const maxAffordable = selectedItem
    ? Math.min(MAX_BUY, Math.max(1, Math.floor(coins / selectedItem.price)))
    : 1;

  const parsedQty = Math.max(1, Math.min(maxAffordable, Number(quantity) || 1));
  const totalCost = selectedItem ? selectedItem.price * parsedQty : 0;

  const handleConfirmBuy = async () => {
    if (!selectedItem || buying) return;
    setBuying(true);
    setStatusMsg({ type: '', text: '' });

    try {
      const res = await fetch(`${apiBase}/shop/buy`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          uuid,
          furniture_id: selectedItem.id,
          amount: parsedQty,
        }),
      });
      const data = await res.json();

      if (data.success) {
        setCoins(data.currency);
        setInventory(data.inventory);
        setStatusMsg({
          type: 'success',
          text: `Bought ${parsedQty}x ${selectedItem.name}!`,
        });
        setSelectedItem(null);
        setQuantity(1);
      } else {
        setStatusMsg({
          type: 'error',
          text: data.error || 'Could not complete purchase.',
        });
      }
    } catch (err) {
      setStatusMsg({ type: 'error', text: 'Network error buying item.' });
    } finally {
      setBuying(false);
    }
  };

  const totalOwned = inventory?.total_owned || {};

  return (
    <div className="flex flex-col h-full">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-2xl font-black text-paw-dark">Shop</h2>
        {statusMsg.text && (
          <span
            data-testid="shop-status"
            className={`text-xs font-bold px-3 py-1 rounded-lg border-2 ${
              statusMsg.type === 'error'
                ? 'bg-red-100 border-red-600 text-red-700'
                : 'bg-green-100 border-green-700 text-green-800'
            }`}
          >
            {statusMsg.text}
          </span>
        )}
      </div>

      {loading ? (
        <div className="flex-1 flex items-center justify-center">
          <span className="font-bold text-paw-dark/60">Loading shop...</span>
        </div>
      ) : (
        <div className="grid grid-cols-2 gap-3 pb-2">
          {Object.entries(items).map(([id, item]) => {
            const ownedCount = totalOwned[id] || 0;
            const canAfford = coins >= item.price;

            return (
              <div
                key={id}
                data-testid={`shop-item-${id}`}
                className="bg-paw-base/70 border-2 border-paw-dark rounded-2xl p-3 flex flex-col justify-between shadow-sm"
              >
                <div className="flex items-center space-x-3 mb-3">
                  <div className="w-14 h-14 bg-paw-panel border-2 border-paw-dark/30 rounded-xl flex items-center justify-center overflow-hidden shrink-0 p-1">
                    {!imgErrors[id] ? (
                      <img
                        src={item.sprite}
                        alt={item.name}
                        onError={() =>
                          setImgErrors((prev) => ({ ...prev, [id]: true }))
                        }
                        className="w-full h-full object-contain"
                      />
                    ) : (
                      <span className="text-[10px] font-bold text-paw-dark/50 text-center">
                        {item.name}
                      </span>
                    )}
                  </div>

                  <div className="min-w-0">
                    <h3 className="font-black text-paw-dark text-sm truncate">
                      {item.name}
                    </h3>
                    <p className="text-xs font-bold text-paw-dark/60">
                      Owned: {ownedCount}
                    </p>
                  </div>
                </div>

                <button
                  data-testid={`buy-${id}`}
                  disabled={!canAfford}
                  onClick={() => openBuyModal(id, item)}
                  className={`w-full py-1.5 rounded-xl font-bold text-sm flex items-center justify-center space-x-1.5 transition-all ${
                    !canAfford
                      ? 'bg-paw-dark/30 text-paw-panel/70 cursor-not-allowed'
                      : 'bg-paw-dark text-paw-panel hover:scale-[1.02] shadow-sm'
                  }`}
                >
                  <span>Buy</span>
                  <Coins size={14} />
                  <span>{item.price}</span>
                </button>
              </div>
            );
          })}
        </div>
      )}

      {/* PURCHASE CONFIRMATION MODAL */}
      {selectedItem && (
        <div
          className="fixed inset-0 bg-paw-dark/40 backdrop-blur-sm flex items-center justify-center z-50"
          onClick={closeBuyModal}
        >
          <div
            data-testid="buy-modal"
            onClick={(e) => e.stopPropagation()}
            className="bg-paw-panel border-4 border-paw-dark p-5 rounded-2xl shadow-xl w-72 flex flex-col space-y-4"
          >
            <div className="flex items-center space-x-3">
              <div className="w-12 h-12 bg-paw-base border-2 border-paw-dark/30 rounded-xl flex items-center justify-center overflow-hidden p-1 shrink-0">
                {!imgErrors[selectedItem.id] ? (
                  <img
                    src={selectedItem.sprite}
                    alt={selectedItem.name}
                    className="w-full h-full object-contain"
                  />
                ) : (
                  <span className="text-[10px] font-bold text-paw-dark/50 text-center">
                    {selectedItem.name}
                  </span>
                )}
              </div>
              <div>
                <h3 className="font-black text-paw-dark text-lg leading-tight">
                  {selectedItem.name}
                </h3>
                <p className="text-xs font-bold text-paw-dark/60">
                  {selectedItem.price} coins each (Max: {maxAffordable})
                </p>
              </div>
            </div>

            {/* QUANTITY SLIDER + NUMBER INPUT */}
            <div className="flex flex-col space-y-2">
              <div className="flex items-center justify-between">
                <label className="text-sm font-bold text-paw-dark">
                  Quantity
                </label>
                <input
                  type="number"
                  data-testid="buy-qty-input"
                  min={1}
                  max={maxAffordable}
                  value={quantity}
                  onChange={(e) => {
                    const val = e.target.value;
                    if (val === '') {
                      setQuantity('');
                      return;
                    }
                    const num = Math.max(
                      1,
                      Math.min(maxAffordable, parseInt(val, 10) || 1)
                    );
                    setQuantity(num);
                  }}
                  onBlur={() => setQuantity(parsedQty)}
                  className="w-20 px-2 py-1 rounded-lg border-2 border-paw-dark bg-white text-paw-dark font-black text-sm text-center focus:outline-none"
                />
              </div>

              <input
                type="range"
                data-testid="buy-qty-slider"
                min={1}
                max={maxAffordable}
                value={parsedQty}
                onChange={(e) => setQuantity(Number(e.target.value))}
                disabled={maxAffordable <= 1}
                className="w-full accent-paw-dark cursor-pointer disabled:opacity-40"
              />
            </div>

            {/* TOTAL COST */}
            <div className="flex items-center justify-between bg-paw-base/70 border-2 border-paw-dark/20 rounded-xl px-3 py-2">
              <span className="text-sm font-bold text-paw-dark">Total</span>
              <span className="flex items-center space-x-1 font-black text-paw-dark">
                <Coins size={16} />
                <span data-testid="buy-total-cost">{totalCost}</span>
              </span>
            </div>

            {/* ACTIONS */}
            <div className="flex flex-col space-y-2">
              <button
                data-testid="confirm-buy-btn"
                disabled={buying || totalCost > coins}
                onClick={handleConfirmBuy}
                className="w-full bg-paw-dark text-paw-panel py-2 rounded-xl font-bold text-sm hover:scale-[1.02] transition-transform disabled:opacity-50"
              >
                {buying
                  ? 'Purchasing...'
                  : `Confirm (${parsedQty}x for ${totalCost})`}
              </button>

              <button
                type="button"
                data-testid="cancel-buy-btn"
                disabled={buying}
                onClick={closeBuyModal}
                className="text-paw-dark/70 font-bold text-sm hover:text-paw-dark underline"
              >
                Cancel
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}