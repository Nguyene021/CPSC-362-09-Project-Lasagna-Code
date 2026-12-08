import { useState, useEffect } from 'react';

function getTodayDateString() {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, '0');
  const d = String(now.getDate()).padStart(2, '0');
  return `${y}-${m}-${d}`;
}

function formatDueTime(raw) {
  if (!raw) return '';
  const match = raw.match(/^(\d{4})-(\d{2})-(\d{2}) (\d{2}):(\d{2})$/);
  let dateObj;
  if (match) {
    const [, y, mo, d, h, mi] = match.map(Number);
    dateObj = new Date(y, mo - 1, d, h, mi);
  } else {
    dateObj = new Date(raw);
  }
  if (Number.isNaN(dateObj.getTime())) return raw;
  return dateObj.toLocaleString([], {
    month: 'short',
    day: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  });
}

export default function TaskUI({
  apiBase,
  uuid,
  tasks,
  setTasks,
  setCoins,
  setPet,
}) {
  const [showForm, setShowForm] = useState(false);
  const [taskName, setTaskName] = useState('');
  const [description, setDescription] = useState('');
  const [dueDate, setDueDate] = useState(getTodayDateString());
  const [dueTime, setDueTime] = useState('11:59');
  const [meridiem, setMeridiem] = useState('PM');
  const [statusMsg, setStatusMsg] = useState('');
  const [loading, setLoading] = useState(false);
  const [expiredNotice, setExpiredNotice] = useState(null);

  // Run expired task check every time the user opens/switches back to the Tasks tab
  useEffect(() => {
    const syncExpired = async () => {
      try {
        const res = await fetch(`${apiBase}/tasks/check-expired/${uuid}`, {
          method: 'POST',
        });
        const data = await res.json();
        if (data.success) {
          setTasks(data.taskDict ?? {});
          if (typeof data.currentHunger === 'number' && setPet) {
            setPet((prev) => ({ ...prev, currentHunger: data.currentHunger }));
          }
          if (data.expired_tasks && data.expired_tasks.length > 0) {
            setExpiredNotice({
              tasks: data.expired_tasks,
              hungerLost: data.hunger_lost ?? 0,
            });
          }
        }
      } catch (err) {
        console.error('Failed to check expired tasks:', err);
      }
    };

    syncExpired();
  }, [apiBase, uuid, setTasks, setPet]);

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
          due_date: dueDate,
          due_time: dueTime,
          meridiem,
        }),
      });
      const data = await res.json();

      if (data.success && data.task) {
        setTasks((prev) => ({ ...prev, [data.task.taskID]: data.task }));
        setTaskName('');
        setDescription('');
        setDueDate(getTodayDateString());
        setDueTime('11:59');
        setMeridiem('PM');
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
      <div className="flex justify-between items-center mb-1">
        <div>
          <h2 className="text-2xl font-black text-paw-dark">My Tasks</h2>
          <p className="text-xs font-bold text-paw-dark/60">
            {taskEntries.length}/10 active tasks
          </p>
        </div>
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

          {/* Calendar Date + 12-Hour Time + AM/PM */}
          <div className="flex items-center space-x-2">
            <input
              data-testid="input-task-date"
              type="date"
              min={getTodayDateString()}
              value={dueDate}
              onChange={(e) => setDueDate(e.target.value)}
              required
              className="flex-1 px-3 py-2 rounded-xl border-2 border-paw-dark/40 bg-paw-panel text-paw-dark font-bold text-sm"
            />
            <input
              data-testid="input-task-time"
              type="text"
              placeholder="11:59"
              value={dueTime}
              onChange={(e) => setDueTime(e.target.value)}
              required
              className="w-20 px-3 py-2 rounded-xl border-2 border-paw-dark/40 bg-paw-panel text-paw-dark font-bold text-sm text-center"
            />
            <select
              data-testid="input-task-meridiem"
              value={meridiem}
              onChange={(e) => setMeridiem(e.target.value)}
              className="px-2.5 py-2 rounded-xl border-2 border-paw-dark/40 bg-paw-panel text-paw-dark font-bold text-sm"
            >
              <option value="AM">AM</option>
              <option value="PM">PM</option>
            </select>
          </div>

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
            className="bg-paw-base p-4 rounded-2xl border-2 border-paw-dark shadow-sm flex justify-between items-center gap-3"
          >
            <div className="min-w-0">
              <div className="flex items-center space-x-2">
                <h3 className="font-bold text-lg text-paw-dark truncate">{task.name}</h3>
                {task.isDaily && (
                  <span className="bg-amber-200 border border-paw-dark text-paw-dark text-[10px] font-black px-1.5 py-0.5 rounded-md shrink-0">
                    Daily
                  </span>
                )}
              </div>
              <p className="text-xs font-semibold text-paw-dark/70">{task.description}</p>
              <p className="text-xs font-bold text-paw-dark/60 mt-1">
                Reward: {task.pointValue} Coins • Due: {formatDueTime(task.expireTime)}
              </p>
            </div>

            <label className="bg-paw-dark text-paw-panel px-3 py-2 rounded-xl text-xs font-bold cursor-pointer hover:scale-105 transition-transform shrink-0">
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
      {/* EXPIRED TASKS POPUP MODAL */}
      {expiredNotice && (
        <div
          className="fixed inset-0 bg-paw-dark/40 backdrop-blur-sm flex items-center justify-center z-50"
          onClick={() => setExpiredNotice(null)}
        >
          <div
            data-testid="expired-tasks-modal"
            onClick={(e) => e.stopPropagation()}
            className="bg-paw-panel border-4 border-paw-dark p-5 rounded-2xl shadow-xl w-80 flex flex-col space-y-3"
          >
            <div>
              <h3 className="font-black text-paw-dark text-lg leading-tight">
                {expiredNotice.tasks.length === 1
                  ? 'Task Expired!'
                  : `${expiredNotice.tasks.length} Tasks Expired!`}
              </h3>
              <p className="text-xs font-bold text-red-600 mt-0.5">
                Pet hunger -{expiredNotice.hungerLost}
              </p>
            </div>

            <div className="bg-paw-base/70 border-2 border-paw-dark/20 rounded-xl p-3 max-h-48 overflow-y-auto space-y-2">
              {expiredNotice.tasks.map((task) => (
                <div
                  key={task.taskID}
                  className="border-b border-paw-dark/15 last:border-b-0 pb-1.5 last:pb-0"
                >
                  <p className="font-bold text-sm text-paw-dark leading-snug">
                    {task.name}
                  </p>
                  <p className="text-[11px] font-semibold text-paw-dark/60">
                    Was due: {formatDueTime(task.expireTime)}
                  </p>
                </div>
              ))}
            </div>

            <button
              type="button"
              data-testid="close-expired-modal-btn"
              onClick={() => setExpiredNotice(null)}
              className="w-full bg-paw-dark text-paw-panel py-2 rounded-xl font-bold text-sm hover:scale-[1.02] transition-transform"
            >
              Got it
            </button>
          </div>
        </div>
      )}
    </div>
  );
}