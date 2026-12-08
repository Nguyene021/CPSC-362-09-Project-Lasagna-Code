import { useState } from 'react';

export default function LoginUI({ apiBase, onAuthSuccess }) {
  const [mode, setMode] = useState('login'); // 'login' | 'register'
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const switchMode = (nextMode) => {
    setMode(nextMode);
    setError('');
    setPassword('');
    setConfirmPassword('');
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (mode === 'register' && password !== confirmPassword) {
      setError('Passwords do not match.');
      return;
    }

    setLoading(true);
    const endpoint = mode === 'login' ? '/auth/login' : '/auth/register';

    try {
      const res = await fetch(`${apiBase}${endpoint}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, password }),
      });
      const data = await res.json();

      if (data.success && data.user) {
        onAuthSuccess(data);
      } else {
        setError(data.error || 'Authentication failed.');
      }
    } catch (err) {
      setError('Network error connecting to server.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-paw-base flex items-center justify-center p-6">
      <div className="w-[400px] bg-paw-panel border-2 border-paw-dark rounded-2xl shadow-xl overflow-hidden flex flex-col">
        {/* HEADER */}
        <div className="border-b-2 border-paw-dark bg-paw-base/50 px-6 py-5 text-center">
          <h1 className="font-black text-paw-dark text-3xl tracking-wide">
            Pawgress
          </h1>
          <p className="text-xs font-bold text-paw-dark/60 mt-1">
            Complete tasks, earn coins, care for your pet
          </p>
        </div>

        {/* MODE TOGGLE */}
        <div className="grid grid-cols-2 border-b-2 border-paw-dark bg-paw-base/30">
          <button
            type="button"
            data-testid="auth-tab-login"
            onClick={() => switchMode('login')}
            className={`py-3 font-black text-sm transition-colors ${
              mode === 'login'
                ? 'bg-paw-dark text-paw-panel'
                : 'text-paw-dark hover:bg-paw-dark/10'
            }`}
          >
            Log In
          </button>
          <button
            type="button"
            data-testid="auth-tab-register"
            onClick={() => switchMode('register')}
            className={`py-3 font-black text-sm transition-colors ${
              mode === 'register'
                ? 'bg-paw-dark text-paw-panel'
                : 'text-paw-dark hover:bg-paw-dark/10'
            }`}
          >
            Create Account
          </button>
        </div>

        {/* FORM */}
        <form onSubmit={handleSubmit} className="p-6 flex flex-col space-y-4">
          <div className="flex flex-col space-y-1">
            <label className="text-xs font-black text-paw-dark uppercase tracking-wide">
              Username
            </label>
            <input
              data-testid="auth-username"
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="e.g. mikey"
              required
              autoFocus
              className="px-3 py-2 rounded-xl border-2 border-paw-dark/50 bg-white text-paw-dark font-bold focus:outline-none focus:border-paw-dark"
            />
          </div>

          <div className="flex flex-col space-y-1">
            <label className="text-xs font-black text-paw-dark uppercase tracking-wide">
              Password
            </label>
            <input
              data-testid="auth-password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder={mode === 'register' ? 'At least 6 characters' : '••••••••'}
              required
              className="px-3 py-2 rounded-xl border-2 border-paw-dark/50 bg-white text-paw-dark font-bold focus:outline-none focus:border-paw-dark"
            />
          </div>

          {mode === 'register' && (
            <div className="flex flex-col space-y-1">
              <label className="text-xs font-black text-paw-dark uppercase tracking-wide">
                Confirm Password
              </label>
              <input
                data-testid="auth-confirm-password"
                type="password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="Re-enter password"
                required
                className="px-3 py-2 rounded-xl border-2 border-paw-dark/50 bg-white text-paw-dark font-bold focus:outline-none focus:border-paw-dark"
              />
            </div>
          )}

          {error && (
            <div
              data-testid="auth-error"
              className="bg-red-100 border-2 border-red-600 text-red-700 px-3 py-2 rounded-xl text-xs font-bold text-center"
            >
              {error}
            </div>
          )}

          <button
            type="submit"
            data-testid="auth-submit-btn"
            disabled={loading}
            className="w-full bg-paw-dark text-paw-panel py-2.5 rounded-xl font-black text-sm hover:scale-[1.02] transition-transform disabled:opacity-50 shadow-sm mt-1"
          >
            {loading
              ? 'Please wait...'
              : mode === 'login'
              ? 'Log In'
              : 'Create Account'}
          </button>
        </form>
      </div>
    </div>
  );
}