/**
 * WildlifeWatch authentication entry point.
 */
import { useEffect, useState } from 'react';
import { ArrowRight, CheckCircle2, Eye, EyeOff, Leaf, LockKeyhole, Mail, ScanSearch, ShieldCheck, UserRound } from 'lucide-react';
import App from './App.jsx';
import LandingPage from './LandingPage.jsx';

const SUPPORT_EMAIL = import.meta.env.VITE_SUPPORT_EMAIL || 'yourname@example.com';

async function request(path, options = {}) {
  let response;
  try { response = await fetch(path, { credentials: 'same-origin', ...options }); }
  catch (error) { throw new Error('Cannot connect to the server. Start FastAPI on port 8000.'); }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = data.detail;
    const reason = typeof detail === 'string' ? detail : Array.isArray(detail) ? detail.map(item => item.msg).join('; ') : `Request failed (${response.status}).`;
    const error = new Error(reason); error.status = response.status; throw error;
  }
  return data;
}

export default function AuthGate() {
  const [user, setUser] = useState(null);
  const [checking, setChecking] = useState(true);
  const [mode, setMode] = useState('public');
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [recoveryCode, setRecoveryCode] = useState('');
  const [userRecoveryCode, setUserRecoveryCode] = useState('');
  const [recoveryPurpose, setRecoveryPurpose] = useState('');
  const [notice, setNotice] = useState('');
  const [visible, setVisible] = useState(false);
  const [error, setError] = useState('');
  const [working, setWorking] = useState(false);

  useEffect(() => {
    let active = true;
    request('/api/auth/me').then(data => { if (active) setUser(data.user); }).catch(() => {}).finally(() => { if (active) setChecking(false); });
    return () => { active = false; };
  }, []);

  async function submit(event) {
    event.preventDefault();
    if (working) return;
    setError('');
    if (mode === 'register') {
      if (name.trim().length < 2) return setError('Please enter your full name.');
      if (password.length < 10) return setError('Use a password with at least 10 characters.');
      if (password !== confirm) return setError('Passwords do not match.');
    }
    if (mode === 'recover') {
      if (!recoveryCode.trim()) return setError('Enter the recovery code saved during registration.');
      if (password.length < 10) return setError('Use a new password with at least 10 characters.');
      if (password !== confirm) return setError('Passwords do not match.');
    }
    setWorking(true);
    try {
      const payload = mode === 'register' ? { name: name.trim(), email: email.trim(), password } : mode === 'recover' ? { email: email.trim(), recovery_code: recoveryCode.trim(), new_password: password } : { email: email.trim(), password };
      const endpoint = mode === 'register' ? 'register' : mode === 'recover' ? 'recover' : 'login';
      const data = await request(`/api/auth/${endpoint}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
      setPassword(''); setConfirm(''); setRecoveryCode('');
      if (data.recovery_code) { setUserRecoveryCode(data.recovery_code); setRecoveryPurpose(mode); }
      if (data.user) setUser(data.user); else setMode('login');
    } catch (err) { setError(err.message); } finally { setWorking(false); }
  }

  async function logout() {
    try {
      await request('/api/auth/logout', { method: 'POST' });
      setUser(null); setMode('login'); setPassword(''); setConfirm(''); setError(''); setUserRecoveryCode('');
    } catch (err) { setError(err.message); }
  }

  if (!checking && userRecoveryCode) return <main className="lw-login-page">
    <section className="lw-recovery-panel" aria-labelledby="lw-recovery-title">
      <span className="lw-auth-logo"><ShieldCheck size={27}/></span>
      <h1 id="lw-recovery-title">Save your recovery code</h1>
      <p>{recoveryPurpose === 'register' ? 'Your WildlifeWatch account is ready.' : 'Your password has been reset.'} Save this private code somewhere safe. It is shown only once.</p>
      <code className="lw-recovery-code">{userRecoveryCode}</code>
      <button className="lw-login-submit" type="button" onClick={() => { setUserRecoveryCode(''); setRecoveryPurpose(''); setError(''); }}>{user ? 'I saved it — open dashboard' : 'I saved it — go to login'}</button>
      <small>No recovery emails are sent. This is a local laptop application.</small>
    </section>
  </main>;

  if (checking) return <main className="lw-auth-loading" role="status">
    <span className="lw-auth-logo"><ScanSearch size={26}/></span>
    <strong>Wildlife<span>Watch</span></strong>
    <p>Checking your session…</p>
  </main>;

  if (user) return <App user={user} onLogout={logout} />;

  if (mode === 'public') return <LandingPage
    onDashboard={() => { setMode('login'); setError(''); }}
    onRegister={() => { setMode('register'); setError(''); setPassword(''); setConfirm(''); }}
  />;

  if (mode === 'recover') return <main className="lw-login-page">
    <section className="lw-recovery-panel" aria-labelledby="lw-forgot-title">
      <span className="lw-auth-logo"><LockKeyhole size={26}/></span>
      <h1 id="lw-forgot-title">Reset password</h1>
      <p>Enter your email, saved recovery code and a new password. This only resets an account on this laptop.</p>
      <form className="lw-login-form" onSubmit={submit}>
        <label htmlFor="lw-recovery-email">Email address</label>
        <div className="lw-login-control"><Mail size={18}/><input id="lw-recovery-email" type="email" required value={email} onChange={e => setEmail(e.target.value)} placeholder="your@email.com" /></div>
        <label htmlFor="lw-recovery-secret">Recovery code</label>
        <div className="lw-login-control"><ShieldCheck size={18}/><input id="lw-recovery-secret" required autoComplete="off" value={recoveryCode} onChange={e => setRecoveryCode(e.target.value)} placeholder="Code saved during registration" /></div>
        <label htmlFor="lw-recovery-password">New password</label>
        <div className="lw-login-control"><LockKeyhole size={18}/><input id="lw-recovery-password" type="password" required minLength={10} value={password} onChange={e => setPassword(e.target.value)} placeholder="At least 10 characters" /></div>
        <label htmlFor="lw-recovery-confirm">Confirm new password</label>
        <div className="lw-login-control"><LockKeyhole size={18}/><input id="lw-recovery-confirm" type="password" required value={confirm} onChange={e => setConfirm(e.target.value)} placeholder="Confirm your new password" /></div>
        {error && <p className="lw-login-error" role="alert">{error}</p>}
        <button className="lw-login-submit" type="submit" disabled={working}>{working ? 'Resetting…' : 'Reset password'}</button>
      </form>
      <p className="lw-login-support" style={{marginTop:18}}>No code? If this is your own local laptop, use the developer reset command in the included README.</p>
      <p className="lw-login-switch"><button type="button" onClick={() => {setMode('login'); setError(''); setPassword(''); setConfirm('');}}>Back to login</button></p>
    </section>
  </main>;

  if (mode === 'login') return <main className="lw-login-page">
    <div className="lw-login-card">
      <section className="lw-login-form-side" aria-label="Sign in to WildlifeWatch">
        <div className="lw-login-content">
          <header className="lw-login-heading">
            <button type="button" className="lw-auth-home-link" onClick={() => { setMode('public'); setError(''); }}>← Back to website</button>
            <h1>Welcome back!</h1>
            <p>Sign in to your account to access WildlifeWatch.</p>
          </header>
          <form className="lw-login-form" onSubmit={submit}>
            <label htmlFor="lw-login-email">Email address</label>
            <div className="lw-login-control">
              <Mail size={18} aria-hidden="true" />
              <input id="lw-login-email" type="email" name="email" autoComplete="email" required maxLength={254} value={email} onChange={e => setEmail(e.target.value)} placeholder="Enter your email address" />
            </div>
            <label htmlFor="lw-login-password">Password</label>
            <div className="lw-login-control">
              <LockKeyhole size={18} aria-hidden="true" />
              <input id="lw-login-password" type={visible ? 'text' : 'password'} name="password" autoComplete="current-password" required value={password} onChange={e => setPassword(e.target.value)} placeholder="Enter your password" />
              <button type="button" className="lw-login-eye" onClick={() => setVisible(v => !v)} aria-label={visible ? 'Hide password' : 'Show password'}>
                {visible ? <EyeOff size={19} /> : <Eye size={19} />}
              </button>
            </div>
            {error && <p className="lw-login-error" role="alert">{error}</p>}
            <button type="button" className="lw-forgot-link" onClick={() => { setMode('recover'); setError(''); setPassword(''); setConfirm(''); }}>Forgot password?</button>
            <button className="lw-login-submit" type="submit" disabled={working}>
              {working ? 'Signing in…' : 'Login'}
            </button>
          </form>
          <p className="lw-login-switch">New to WildlifeWatch?{' '}
            <button type="button" onClick={() => { setMode('register'); setError(''); setPassword(''); setConfirm(''); setVisible(false); }}>Create an account</button>
          </p>
          <p className="lw-login-support">Need help? Email us at{' '}<a href={`mailto:${SUPPORT_EMAIL}`}>{SUPPORT_EMAIL}</a></p>
        </div>
      </section>
      <div className="lw-login-image-side lw-wildlife-visual" aria-label="Wildlife monitoring illustration">
        <div className="lw-wildlife-rings" aria-hidden="true" />
        <ScanSearch className="lw-wildlife-mark" size={80} strokeWidth={1.2} aria-hidden="true" />
        <div className="lw-wildlife-caption"><span>WILDLIFE INTELLIGENCE</span>
          <strong>Protect. Observe. Understand.</strong>
          <p>Video-based wildlife monitoring for Leopard, Striped Hyena, and Wild Boar.</p>
        </div>
      </div>
    </div>
  </main>;

  return <main className="lw-register-page">
    <div className="lw-register-shell">
      <header className="lw-register-nav">
        <div className="lw-register-brand">
          <span className="lw-register-brand-icon" aria-hidden="true"><ScanSearch size={21} /></span>
          <span>Wildlife<strong>Watch</strong></span>
        </div>
        <div className="lw-register-top-login">
          <button type="button" onClick={() => setMode('public')}>Website</button>
          <span>Already have an account?</span>
          <button type="button" onClick={() => { setMode('login'); setError(''); setPassword(''); setConfirm(''); setVisible(false); }}>Login</button>
        </div>
      </header>

      <div className="lw-register-main">
        <section className="lw-register-form-column" aria-labelledby="lw-register-title">
          <p className="lw-register-overline">JOIN THE WILDLIFE MONITORING WORKSPACE</p>
          <h1 id="lw-register-title">Create an account</h1>
          <p className="lw-register-description">Get started with secure, video-based wildlife monitoring.</p>

          <form className="lw-register-form" onSubmit={submit}>
            <label className="lw-register-field" htmlFor="lw-register-name">
              <span>Full name</span>
              <div className="lw-register-input-wrap">
                <UserRound size={17} aria-hidden="true" />
                <input id="lw-register-name" type="text" name="name" required minLength={2} maxLength={80} autoComplete="name" value={name} onChange={e => setName(e.target.value)} placeholder="Enter your full name" />
              </div>
            </label>
            <label className="lw-register-field" htmlFor="lw-register-email">
              <span>Email address</span>
              <div className="lw-register-input-wrap">
                <Mail size={17} aria-hidden="true" />
                <input id="lw-register-email" type="email" name="email" required maxLength={254} autoComplete="email" value={email} onChange={e => setEmail(e.target.value)} placeholder="you@example.com" />
              </div>
            </label>
            <label className="lw-register-field" htmlFor="lw-register-password">
              <span>Password</span>
              <div className="lw-register-input-wrap">
                <LockKeyhole size={17} aria-hidden="true" />
                <input id="lw-register-password" name="password" required minLength={10} type={visible ? 'text' : 'password'} autoComplete="new-password" value={password} onChange={e => setPassword(e.target.value)} placeholder="Minimum 10 characters" />
                <button type="button" className="lw-register-visibility" onClick={() => setVisible(v => !v)} aria-label={visible ? 'Hide password' : 'Show password'}>
                  {visible ? <EyeOff size={18} /> : <Eye size={18} />}
                </button>
              </div>
            </label>
            <label className="lw-register-field" htmlFor="lw-register-confirm">
              <span>Confirm password</span>
              <div className="lw-register-input-wrap">
                <LockKeyhole size={17} aria-hidden="true" />
                <input id="lw-register-confirm" name="confirm" required type="password" autoComplete="new-password" value={confirm} onChange={e => setConfirm(e.target.value)} placeholder="Re-enter your password" />
              </div>
            </label>
            {error && <p className="lw-register-error" role="alert">{error}</p>}
            <button className="lw-register-submit" type="submit" disabled={working}>
              {working ? 'Creating your account…' : 'Create account'}
              {!working && <ArrowRight size={17} aria-hidden="true" />}
            </button>
          </form>
          <p className="lw-register-signin">
            Already have an account?{' '}
            <button type="button" onClick={() => { setMode('login'); setError(''); setPassword(''); setConfirm(''); setVisible(false); }}>Sign in</button>
          </p>
        </section>

        <aside className="lw-register-photo lw-wildlife-visual" aria-label="Wildlife monitoring illustration">
          <div className="lw-wildlife-rings" aria-hidden="true" />
          <ScanSearch className="lw-wildlife-mark" size={68} strokeWidth={1.2} aria-hidden="true" />
          <div className="lw-wildlife-caption"><span>WILDLIFE INTELLIGENCE</span>
            <strong>Protect. Observe. Understand.</strong>
            <p>Built for recorded-video analysis across three target wildlife species.</p>
          </div>
        </aside>
      </div>

      <footer className="lw-register-help">
        <div>
          <strong>Need help getting started?</strong>
          <p>For setup or account questions, contact the project support email.</p>
        </div>
        <a href={`mailto:${SUPPORT_EMAIL}`}>{SUPPORT_EMAIL} <ArrowRight size={16} aria-hidden="true" /></a>
      </footer>
    </div>
  </main>;
}