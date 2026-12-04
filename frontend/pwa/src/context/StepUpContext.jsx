import { createContext, useCallback, useContext, useState } from 'react';
import { ShieldCheck } from 'lucide-react';
import { stepUp } from '../services/adminService';

const StepUpContext = createContext(null);

/**
 * Wraps the admin shell. `useStepUp()` returns authorize(scope, label) which
 * resolves with a fresh, short-lived step-up token for that exact scope.
 * Backend scopes: admin.invite, user.suspend, user.reactivate, user.delete,
 * system.config, audit.view, role.assign, role.revoke, admin:financial,
 * admin:rollout, admin:killswitch, admin:encryption, admin:moderation.
 */
export function StepUpProvider({ children }) {
  const [request, setRequest] = useState(null);
  const [password, setPassword] = useState('');
  const [code, setCode] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const authorize = useCallback((scope, label) => {
    return new Promise((resolve, reject) => {
      setError('');
      setPassword('');
      setCode('');
      setRequest({ scope, label, resolve, reject });
    });
  }, []);

  const cancel = () => {
    if (request) request.reject(new Error('Step-up cancelled'));
    setRequest(null);
    setPassword('');
    setCode('');
    setError('');
  };

  const submit = async (event) => {
    event.preventDefault();
    if (!request) return;
    setBusy(true);
    setError('');
    try {
      const token = await stepUp(password, code, request.scope);
      request.resolve(token);
      setRequest(null);
      setPassword('');
      setCode('');
    } catch (err) {
      setError(err.response?.data?.detail || 'Step-up authentication failed.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <StepUpContext.Provider value={authorize}>
      {children}

      {request && (
        <div className="fixed inset-0 z-[60] bg-black/60 flex items-center justify-center p-4">
          <div className="bg-surface p-6 rounded-xl w-full max-w-md border border-brand-teal/20 shadow-2xl">
            <div className="flex items-start gap-3 mb-4">
              <div className="w-10 h-10 rounded-lg bg-brand-teal/10 text-brand-teal flex items-center justify-center shrink-0">
                <ShieldCheck size={20} />
              </div>
              <div>
                <h3 className="text-lg font-bold text-text-primary font-heading">Step-Up Authentication</h3>
                <p className="text-text-secondary text-sm">
                  {request.label || 'This action'} requires a fresh password and 2FA code.
                </p>
                <p className="text-text-secondary text-[11px] font-mono mt-1">scope: {request.scope}</p>
              </div>
            </div>

            <form onSubmit={submit} className="space-y-3">
              <div>
                <label className="block text-sm font-bold text-text-primary mb-1">Password</label>
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  autoFocus
                  required
                  className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal bg-background"
                />
              </div>
              <div>
                <label className="block text-sm font-bold text-text-primary mb-1">2FA Code</label>
                <input
                  type="text"
                  inputMode="numeric"
                  autoComplete="one-time-code"
                  maxLength={8}
                  value={code}
                  onChange={(e) => setCode(e.target.value)}
                  required
                  className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal bg-background font-mono tracking-widest"
                />
              </div>

              {error && (
                <p className="text-sm text-error bg-error/10 border border-error/20 rounded-lg px-3 py-2">{error}</p>
              )}

              <div className="flex gap-2 pt-1">
                <button
                  type="submit"
                  disabled={busy}
                  className="flex-1 bg-brand-teal text-white py-2 font-bold rounded-lg hover:bg-brand-teal-dark disabled:opacity-60"
                >
                  {busy ? 'Verifying…' : 'Authorise'}
                </button>
                <button
                  type="button"
                  onClick={cancel}
                  className="px-4 py-2 text-text-secondary hover:bg-border rounded-lg"
                >
                  Cancel
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </StepUpContext.Provider>
  );
}

export const useStepUp = () => useContext(StepUpContext);
