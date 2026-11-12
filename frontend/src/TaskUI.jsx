export default function TaskUI() {
  return (
    <div className="flex flex-col space-y-4">
      {/* Section Header & Add Button */}
      <div className="flex justify-between items-center mb-2">
        <h2 className="text-2xl font-black text-paw-dark">My Tasks</h2>
        <button className="bg-paw-dark text-paw-panel w-10 h-10 rounded-full flex items-center justify-center font-bold text-2xl pb-1 shadow-md hover:scale-105 transition-transform">
          +
        </button>
      </div>

      {/* Task Bubble 1 */}
      <div className="bg-paw-base p-5 rounded-2xl border-2 border-paw-dark shadow-sm flex justify-between items-center">
        <div className="flex items-center space-x-4">
          <input type="checkbox" className="w-6 h-6 accent-paw-dark cursor-pointer" />
          <div>
            <h3 className="font-bold text-lg text-paw-dark">Study ECON 102</h3>
            <p className="text-sm font-bold text-paw-dark/60">Reward: 15 Coins</p>
          </div>
        </div>
        <span className="bg-paw-panel border-2 border-paw-dark/30 px-3 py-1 rounded-xl text-sm font-bold text-paw-dark">
          Expires 10/19
        </span>
      </div>

      {/* Task Bubble 2 */}
      <div className="bg-paw-base p-5 rounded-2xl border-2 border-paw-dark shadow-sm flex justify-between items-center opacity-70">
        <div className="flex items-center space-x-4">
          <input type="checkbox" className="w-6 h-6 accent-paw-dark cursor-pointer" />
          <div>
            <h3 className="font-bold text-lg text-paw-dark">Upload Gym Selfie</h3>
            <p className="text-sm font-bold text-paw-dark/60">Reward: 30 Coins (AI Verified)</p>
          </div>
        </div>
        <span className="bg-paw-panel border-2 border-paw-dark/30 px-3 py-1 rounded-xl text-sm font-bold text-paw-dark">
          Expires 10/20
        </span>
      </div>
    </div>
  );
}