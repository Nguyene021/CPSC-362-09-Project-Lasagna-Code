import { useState } from 'react';

export default function TaskUI({ apiBase, uuid, tasks, setTasks, setCoins }) {
  const [showForm, setShowForm] = useState(false);
  const [taskName, setTaskName] = useState('');
  const [description, setDescription] = useState('');
  const [timeLimit, setTimeLimit] = useState(60);
  const [statusMsg, setStatusMsg] = useState('');
  const [loading, setLoading] = useState(false);

  const handleCreateTask = async (e) => {
    e.preventDefault();
    setLoading(true);
    setStatusMsg('');

    try {
      const res = await fetch(`${apiBase}/tasks/create`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          uuid,
          task_name: taskName,
          description,
          time_limit: Number(timeLimit),
        }),
      });
      const data = await res.json();

      if (data.success && data.task) {
        setTasks((prev) => ({ ...prev, [data.task.taskID]: data.task }));
        setTaskName('');
        setDescription('');
        setTimeLimit(60);
        setShowForm(false);
        setStatusMsg(`Created "${data.task.name}" (+${data.task.pointValue} Coins)`);
      } else {
        setStatusMsg(data.error || 'Failed to create task');
      }
    } catch (err) {
      setStatusMsg('Network error creating task');
    } finally {
      setLoading(false);
    }
  };

  const handleCompleteTask = async (taskId, file) => {
    if (!file) return;
    setLoading(true);
    setStatusMsg('Verifying photo with AI...');

    const formData = new FormData();
    formData.append('uuid', uuid);
    formData.append('task_id', taskId);
    formData.append('image', file);

    try {
      const res = await fetch(`${apiBase}/tasks/complete`, {
        method: 'POST',
        body: formData,
      });
      const data = await res.json();

      if (data.success && data.verified) {
        setTasks((prev) => {
          const updated = { ...prev };
          delete updated[taskId];
          return updated;
        });
        setCoins((prev) => prev + (data.points_awarded || 0));
        setStatusMsg(`Verified! +${data.points_awarded} Coins`);
      } else {
        setStatusMsg(data.reason || data.error || 'Verification failed');
      }
    } catch (err) {
      setStatusMsg('Network error verifying task');
    } finally {
      setLoading(false);
    }
  };

  const taskEntries = Object.entries(tasks);

  return (
    <div className="flex flex-col space-y-4">
      {/* Section Header & Add Button */}
      <div className="flex justify-between items-center mb-2">
        <h2 className="text-2xl font-black text-paw-dark">My Tasks</h2>
        <button
          data-testid="add-task-btn"
          onClick={() => setShowForm(!showForm)}
          className="bg-paw-dark text-paw-panel w-10 h-10 rounded-full flex items-center justify-center font-bold text-2xl pb-1 shadow-md hover:scale-105 transition-transform"
        >
          {showForm ? '×' : '+'}
        </button>
      </div>

      {/* Status / Error Feedback */}
      {statusMsg && (
        <div
          data-testid="task-status"
          className="bg-paw-base border-2 border-paw-dark/40 px-4 py-2 rounded-xl text-sm font-bold text-paw-dark"
        >
          {statusMsg}
        </div>
      )}

      {/* Create Task Form */}
      {showForm && (
        <form
          onSubmit={handleCreateTask}
          className="bg-paw-base p-4 rounded-2xl border-2 border-paw-dark flex flex-col space-y-3"
        >
          <input
            data-testid="input-task-name"
            type="text"
            placeholder="Task Name"
            value={taskName}
            onChange={(e) => setTaskName(e.target.value)}
            required
            className="px-3 py-2 rounded-xl border-2 border-paw-dark/40 bg-paw-panel text-paw-dark font-bold"
          />
          <input
            data-testid="input-task-desc"
            type="text"
            placeholder="Description (what should the photo show?)"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            required
            className="px-3 py-2 rounded-xl border-2 border-paw-dark/40 bg-paw-panel text-paw-dark font-bold"
          />
          <input
            data-testid="input-task-time"
            type="number"
            min="1"
            max="1440"
            value={timeLimit}
            onChange={(e) => setTimeLimit(e.target.value)}
            required
            className="px-3 py-2 rounded-xl border-2 border-paw-dark/40 bg-paw-panel text-paw-dark font-bold"
          />
          <button
            data-testid="submit-task-btn"
            type="submit"
            disabled={loading}
            className="bg-paw-dark text-paw-panel py-2 rounded-xl font-bold hover:opacity-90 disabled:opacity-50"
          >
            {loading ? 'Scoring...' : 'Create Task'}
          </button>
        </form>
      )}

      {/* Dynamic Task Bubbles */}
      {taskEntries.length === 0 ? (
        <p className="text-paw-dark/60 font-bold text-center py-6">No active tasks!</p>
      ) : (
        taskEntries.map(([taskId, task]) => (
          <div
            key={taskId}
            data-testid={`task-item-${taskId}`}
            className="bg-paw-base p-5 rounded-2xl border-2 border-paw-dark shadow-sm flex justify-between items-center"
          >
            <div>
              <h3 className="font-bold text-lg text-paw-dark">{task.name}</h3>
              <p className="text-xs font-semibold text-paw-dark/70">{task.description}</p>
              <p className="text-sm font-bold text-paw-dark/60 mt-1">
                Reward: {task.pointValue} Coins
              </p>
            </div>

            <label className="bg-paw-dark text-paw-panel px-3 py-2 rounded-xl text-xs font-bold cursor-pointer hover:scale-105 transition-transform">
              {loading ? '...' : 'Upload Proof'}
              <input
                data-testid={`upload-proof-${taskId}`}
                type="file"
                accept="image/jpeg,image/png,image/webp"
                className="hidden"
                disabled={loading}
                onChange={(e) => handleCompleteTask(taskId, e.target.files[0])}
              />
            </label>
          </div>
        ))
      )}
    </div>
  );
}