/**
 * WildlifeWatch — video analysis UI for three target wildlife species.
 * Classes: Leopard, Striped Hyena, Wild Boar.
 */
import { useCallback, useEffect, useRef, useState } from 'react';
import {
  Activity, ArrowDownToLine, ArrowRight, BellRing, Check, CheckCircle2,
  ChevronDown, CircleAlert, Clock3, CloudUpload, Cpu, FileJson,
  FileVideo, Film, FolderOpen, Gauge, HardDrive, HelpCircle, Info,
  Layers3, Leaf, Menu, MonitorPlay, Pause, Play, Radar,
  RefreshCw, ScanSearch, Settings2, ShieldCheck, SlidersHorizontal,
  Sparkles, Video, Volume2, VolumeX, X, Sun, Moon, Bell,
} from 'lucide-react';

const API_BASE = '';
const MAX_FILE_SIZE = 250 * 1024 * 1024;

const WILDLIFE_SPECIES = [
  { id: 'leopard', label: 'Leopard', symbol: '🐆' },
  { id: 'striped_hyena', label: 'Striped Hyena', symbol: '🐾' },
  { id: 'wild_boar', label: 'Wild Boar', symbol: '🐗' },
];

const ALLOWED = ['.mp4', '.mov', '.avi', '.mkv'];

function formatDuration(value) {
  if (value === null || value === undefined || !Number.isFinite(Number(value))) return '—';
  const seconds = Math.floor(Number(value));
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  const s = seconds % 60;
  return h ? `${h}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}` : `${m}:${String(s).padStart(2, '0')}`;
}
function formatBytes(bytes) { return bytes < 1024 * 1024 ? `${(bytes / 1024).toFixed(1)} KB` : `${(bytes / (1024 * 1024)).toFixed(1)} MB`; }
function formatPercent(value) { return value == null ? '—' : `${(value * 100).toFixed(1)}%`; }
function formatNumber(value) { return value == null ? '—' : Number(value).toLocaleString(); }

async function apiRequest(path, options) {
  let response;
  try { response = await fetch(`${API_BASE}${path}`, options); }
  catch (_) { throw new Error('Cannot reach FastAPI. Start your backend at http://127.0.0.1:8000 and try again.'); }
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    const reason = typeof payload.detail === 'string' ? payload.detail : `Request failed (HTTP ${response.status}).`;
    throw new Error(reason);
  }
  return payload;
}

async function downloadFile(path, filename) {
  const response = await fetch(`${API_BASE}${path}`);
  if (!response.ok) throw new Error(`Download failed (HTTP ${response.status}).`);
  const blob = await response.blob();
  const localUrl = URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = localUrl;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  setTimeout(() => URL.revokeObjectURL(localUrl), 1000);
}

function StatusDot({ active = false, warn = false }) { return <span className={`status-dot ${active ? 'active' : warn ? 'warn' : ''}`} aria-hidden="true" />; }
function PanelTitle({ eyebrow, title, action }) { return <div className="panel-header"><div><p className="eyebrow muted">{eyebrow}</p><h2>{title}</h2></div>{action}</div>; }

function App({ user, onLogout }) {
  const [health, setHealth] = useState(null);
  const [healthError, setHealthError] = useState('');
  const [selectedFile, setSelectedFile] = useState(null);
  const [originalUrl, setOriginalUrl] = useState('');
  const [inspection, setInspection] = useState(null);
  const [job, setJob] = useState(null);
  const [mode, setMode] = useState('original');
  const [isDragging, setIsDragging] = useState(false);
  const [isInspecting, setIsInspecting] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [confidence, setConfidence] = useState(0.45);
  const [samplingInterval, setSamplingInterval] = useState(2);
  const [showSettings, setShowSettings] = useState(true);
  const [activePage, setActivePage] = useState('overview');
  const [theme, setTheme] = useState(() => { try { return localStorage.getItem('wildlifewatch-theme') || 'light'; } catch { return 'light'; } });
  const [pendingSeek, setPendingSeek] = useState(null);
  const reportVideoRef = useRef(null);

  // UPDATED: Renamed from reviewedLeopardCount to reviewedAnimalCount
  const [reviewedAnimalCount, setReviewedAnimalCount] = useState('');
  const [isSavingReviewedCount, setIsSavingReviewedCount] = useState(false);
  const [soundEnabled, setSoundEnabled] = useState(true);
  const [soundNotice, setSoundNotice] = useState('');
  const [wildlifeWarning, setWildlifeWarning] = useState(null);
  const alertAudioRef = useRef(null);
  const seenLiveAlertsRef = useRef(new Set());
  const [rtspUrl, setRtspUrl] = useState('');
  const [cameraStatus, setCameraStatus] = useState({ state: 'stopped', message: 'Camera monitoring is stopped.', alerts: [] });
  const [cameraError, setCameraError] = useState('');
  const [cameraBusy, setCameraBusy] = useState(false);
  const seenCameraAlertsRef = useRef(new Set());
  const fileInputRef = useRef(null);
  const videoRef = useRef(null);

  useEffect(() => {
    document.documentElement.dataset.wwTheme = theme;
    try { localStorage.setItem('wildlifewatch-theme', theme); } catch {}
  }, [theme]);

  const armAlertSound = useCallback(async () => {
    const AudioContextClass = window.AudioContext || window.webkitAudioContext;
    if (!AudioContextClass) { setSoundNotice('This browser does not support buzzer sounds. Visual alerts still work.'); return false; }
    try {
      if (!alertAudioRef.current) alertAudioRef.current = new AudioContextClass();
      if (alertAudioRef.current.state !== 'running') await alertAudioRef.current.resume();
      const ready = alertAudioRef.current.state === 'running';
      if (!ready) setSoundNotice('Audio blocked. Click Test buzzer to enable browser sound.');
      else setSoundNotice('');
      return ready;
    } catch (_) { setSoundNotice('Audio blocked. Click Test buzzer to enable browser sound.'); return false; }
  }, []);

  const playAlertSound = useCallback(async () => {
    if (!(await armAlertSound())) return;
    const ctx = alertAudioRef.current;
    for (let index = 0; index < 3; index += 1) {
      const begins = ctx.currentTime + 0.03 + index * 0.28;
      const oscillator = ctx.createOscillator();
      const gain = ctx.createGain();
      oscillator.type = 'sine';
      oscillator.frequency.setValueAtTime(index === 1 ? 720 : 880, begins);
      gain.gain.setValueAtTime(0.0001, begins);
      gain.gain.exponentialRampToValueAtTime(0.065, begins + 0.025);
      gain.gain.exponentialRampToValueAtTime(0.0001, begins + 0.19);
      oscillator.connect(gain); gain.connect(ctx.destination);
      oscillator.start(begins); oscillator.stop(begins + 0.2);
    }
  }, [armAlertSound]);

  useEffect(() => () => { if (alertAudioRef.current) void alertAudioRef.current.close().catch(() => {}); }, []);

  const refreshHealth = useCallback(async () => {
    try { const value = await apiRequest('/api/health'); setHealth(value); setHealthError(''); }
    catch (err) { setHealth(null); setHealthError(err.message); }
  }, []);

  useEffect(() => { refreshHealth(); const timer = setInterval(refreshHealth, 12000); return () => clearInterval(timer); }, [refreshHealth]);

  useEffect(() => {
    if (activePage !== 'reports' || pendingSeek == null || !reportVideoRef.current) return;
    const player = reportVideoRef.current;
    player.currentTime = pendingSeek;
    player.play().catch(() => {});
    setPendingSeek(null);
  }, [activePage, pendingSeek, mode]);

  useEffect(() => {
    if (!selectedFile) { setOriginalUrl(''); return; }
    const url = URL.createObjectURL(selectedFile);
    setOriginalUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [selectedFile]);

  useEffect(() => {
    if (!job?.job_id || !['queued', 'processing'].includes(job.status)) return;
    let cancelled = false;
    const poll = async () => {
      try {
        const latest = await apiRequest(`/api/jobs/${job.job_id}`);
        if (cancelled) return;
        setJob(latest);
        if (latest.status === 'failed') setError(latest.error || 'Video analysis failed.');
        if (latest.status === 'completed') {
          setMode('annotated');
          setActivePage('reports');
          setMessage('Analysis completed. Your video and detection report are ready.');
        }
      } catch (err) { if (!cancelled) setError(`Could not retrieve analysis status: ${err.message}`); }
    };
    poll();
    const timer = setInterval(poll, 1600);
    return () => { cancelled = true; clearInterval(timer); };
  }, [job?.job_id, job?.status]);

  useEffect(() => {
    let cancelled = false;
    let timer;
    const activeStates = ['starting', 'loading_models', 'connecting', 'monitoring', 'stopping'];
    const pollCamera = async () => {
      try {
        const latest = await apiRequest('/api/camera/status');
        if (cancelled) return;
        setCameraStatus(latest);
        setCameraError(latest.state === 'error' ? (latest.message || 'Camera monitoring failed.') : '');
        for (const alert of (latest.alerts || [])) {
          const key = `camera:${latest.session_id}:${alert.id}`;
          if (seenCameraAlertsRef.current.has(key)) continue;
          seenCameraAlertsRef.current.add(key);
          setWildlifeWarning({
            species: alert.species || 'Wild animal',
            timestamp: alert.video_timestamp || 'Live camera',
            receivedAt: alert.detected_at || null,
            duringAnalysis: true,
            jobId: latest.session_id,
            source: 'live_camera',
          });
          if (soundEnabled) void playAlertSound();
        }
        if (activeStates.includes(latest.state)) {
          timer = setTimeout(pollCamera, 1800);
        }
      } catch (err) {
        if (!cancelled) {
          setCameraError(err.message);
          timer = setTimeout(pollCamera, 4000);
        }
      }
    };
    pollCamera();
    return () => { cancelled = true; if (timer) clearTimeout(timer); };
  }, [soundEnabled, playAlertSound, cameraStatus.state]);

  useEffect(() => {
    if (!job?.job_id) return;
    const alerts = job.live_alerts || [];
    for (const alert of alerts) {
      const key = `${job.job_id}:${alert.id}`;
      if (seenLiveAlertsRef.current.has(key)) continue;
      seenLiveAlertsRef.current.add(key);
      setWildlifeWarning({
        species: alert.species || 'Wild animal', timestamp: alert.video_timestamp || '—',
        receivedAt: alert.detected_at || null, duringAnalysis: true, jobId: job.job_id,
      });
      if (soundEnabled) void playAlertSound();
    }

    if (job.status === 'completed' && job.result && !alerts.length) {
      const fallbackKey = `${job.job_id}:legacy-completed`;
      if (seenLiveAlertsRef.current.has(fallbackKey)) return;
      seenLiveAlertsRef.current.add(fallbackKey);
      const detection = job.result.wildlife_alert || {};
      if (detection.detected) {
        setWildlifeWarning({
          species: "Wildlife", timestamp: detection.first_detection_timestamp || '—',
          duringAnalysis: false, receivedAt: null, jobId: job.job_id,
        });
        if (soundEnabled) void playAlertSound();
      }
    }
  }, [job, soundEnabled, playAlertSound]);

  const finished = job?.status === 'completed' && job.result;
  const running = job && ['queued', 'processing'].includes(job.status);
  const liveAlerts = job?.live_alerts || [];
  const canRun = !!health?.pipeline_available && !!selectedFile && !running && !isSubmitting && !isInspecting;
  const outputUrl = finished ? `${API_BASE}${job.video_url}` : '';
  const shownUrl = mode === 'annotated' && outputUrl ? outputUrl : originalUrl;
  const result = finished ? job.result : null;

  // UPDATED: Use verified_unique_animals
  const verifiedCount = result?.verified_unique_animals;
  const isVerifiedCount = Number.isInteger(verifiedCount) && verifiedCount >= 0;

  function chooseFile(file) {
    if (!file) return;
    const ext = `.${file.name.split('.').pop()?.toLowerCase()}`;
    if (!ALLOWED.includes(ext)) { setError('Unsupported file type. Select an MP4, MOV, AVI or MKV video.'); return; }
    if (file.size > MAX_FILE_SIZE) { setError('Video is too large. The upload limit is 250 MiB.'); return; }
    if (running) { setError('Wait for the current video analysis to finish before selecting another video.'); return; }
    setSelectedFile(file); setInspection(null); setJob(null); setReviewedAnimalCount(''); setWildlifeWarning(null); setMode('original'); setError('');
    setMessage('Video selected. Choose “Inspect video” to verify metadata.');
    if (fileInputRef.current) fileInputRef.current.value = '';
  }

  async function inspectVideo() {
    if (!selectedFile) return;
    setIsInspecting(true); setError(''); setMessage('');
    const form = new FormData(); form.append('file', selectedFile);
    try {
      const info = await apiRequest('/api/videos/inspect', { method: 'POST', body: form });
      setInspection(info);
      setMessage('Video inspected successfully. Metadata comes from OpenCV; no AI detection was run.');
    } catch (err) { setError(err.message); } finally { setIsInspecting(false); }
  }

  async function startDetection() {
    if (!canRun) return;
    if (soundEnabled) void armAlertSound();
    setIsSubmitting(true); setError(''); setMessage(''); setMode('original'); setWildlifeWarning(null); setReviewedAnimalCount('');
    const form = new FormData();
    form.append('file', selectedFile); form.append('confidence', String(confidence)); form.append('sampling_interval_seconds', String(samplingInterval));
    try {
      const queued = await apiRequest('/api/videos/process', { method: 'POST', body: form });
      setJob({ ...queued, progress: 0, result: null });
      setMessage('Detection job queued. Processing speed depends on CPU/GPU and video length.');
    } catch (err) { setError(err.message); if (err.message.toLowerCase().includes('pipeline')) refreshHealth(); }
    finally { setIsSubmitting(false); }
  }

  async function startCameraMonitoring() {
    if (!health?.pipeline_available || cameraBusy) return;
    if (soundEnabled) void armAlertSound();
    setCameraBusy(true);
    setCameraError('');
    try {
      const payload = {
        rtsp_url: rtspUrl.trim(),
        confidence,
        sampling_interval_seconds: samplingInterval,
      };
      const started = await apiRequest('/api/camera/start', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      setCameraStatus({ ...started, alerts: [] });
      setMessage('Live camera monitoring is starting.');
    } catch (err) {
      setCameraError(err.message);
    } finally {
      setCameraBusy(false);
    }
  }

  async function stopCameraMonitoring() {
    if (cameraBusy) return;
    setCameraBusy(true);
    setCameraError('');
    try {
      const stopped = await apiRequest('/api/camera/stop', { method: 'POST' });
      setCameraStatus(previous => ({ ...previous, ...stopped }));
    } catch (err) {
      setCameraError(err.message);
    } finally {
      setCameraBusy(false);
    }
  }

  async function saveReviewedCount() {
    if (!finished || !job?.job_id) return;
    const countText = reviewedAnimalCount.trim();
    const count = Number(countText);
    if (!/^\d+$/.test(countText) || !Number.isSafeInteger(count) || count > 10000) {
      setError('Enter a whole number between 0 and 10000.'); return;
    }
    setIsSavingReviewedCount(true); setError('');
    try {
      // UPDATED: Endpoint changed to verify-animal-count
      const saved = await apiRequest(`/api/jobs/${job.job_id}/verify-animal-count`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ count }),
      });
      setJob(previous => ({ ...previous, result: saved.result }));
      setMessage(`Verified animal count saved: ${count}. The JSON report is updated.`);
    } catch (err) { setError(`Could not save verified count: ${err.message}`); }
    finally { setIsSavingReviewedCount(false); }
  }

  async function handleDownload(path, name) {
    try { setError(''); await downloadFile(path, name); } catch (err) { setError(err.message); }
  }

  function goToEvent(event) {
    if (!outputUrl) return;
    setPendingSeek(event.start_seconds); setMode('annotated');
    setActivePage('reports');
  }

  const navItems = [
    ['overview', 'Overview', Layers3],
    ['video', 'Video Analyzer', MonitorPlay],
    ['live', 'Live Monitoring', Video],
    ['gallery', 'Detection Gallery', Radar],
    ['reports', 'Reports', Activity],
    ['settings', 'Settings', Settings2],
  ];

  return <div className="app-shell ww-dashboard" data-page={activePage} data-theme={theme}>
    <header className="ww-app-header">
      <a className="ww-app-brand" href="#overview" onClick={() => setActivePage('overview')}>
        <span className="ww-app-mark"><ScanSearch size={22}/></span>
        <span>Wildlife<strong>Watch</strong><small>WILDLIFE INTELLIGENCE</small></span>
      </a>
      <nav className="ww-top-nav" aria-label="Dashboard navigation">
        {navItems.map(([id, label, Icon]) => <button key={id} type="button" className={activePage === id ? 'active' : ''} onClick={() => setActivePage(id)}><Icon size={16}/><span>{label}</span></button>)}
      </nav>
      <div className="ww-header-actions">
        <span className="ww-api-state"><StatusDot active={!!health && !healthError}/>{health ? 'Online' : 'Offline'}</span>
        <button type="button" className="ww-theme-toggle" title={`Switch to ${theme === 'light' ? 'dark' : 'light'} mode`} aria-label={`Switch to ${theme === 'light' ? 'dark' : 'light'} mode`} onClick={() => setTheme(value => value === 'light' ? 'dark' : 'light')}>{theme === 'light' ? <Moon size={18}/> : <Sun size={18}/>}</button>
        <span className="ww-user-name">{user?.name || 'User'}</span>
        <button type="button" className="lw-logout-button" onClick={onLogout}>Log out</button>
      </div>
    </header>
    <main className="main-content" id="overview">
      <header className="topbar ww-page-toolbar">
        <div className="topbar-left"><span className="breadcrumb">Workspace</span><span className="breadcrumb-sep">/</span><span className="breadcrumb active">{navItems.find(item => item[0] === activePage)?.[1] || 'Overview'}</span></div>
        <div className="topbar-right"><span className="build-tag"><span className="build-dot"/> THREE TARGET SPECIES</span><button onClick={refreshHealth} className="icon-button" title="Refresh backend status" aria-label="Refresh backend status"><RefreshCw size={17}/></button></div>
      </header>

      <div className="content-inner">
        <div className="page-heading">
          <div>
            <p className="eyebrow">DETECTION COMMAND CENTER</p>
            <h1>Wildlife Monitoring <span>Studio<span className="period">.</span></span></h1>
            <p className="heading-subtitle">Upload wildlife footage and review model-reported events for Leopard, Striped Hyena, and Wild Boar.</p>
          </div>
          <div className="heading-status"><StatusDot active={!!health}/> {health ? 'Local system connected' : 'Connection required'}</div>
        </div>

        <section className="hero-banner" aria-label="Project information">
          <div className="hero-noise"/>
          <div className="hero-content">
            <div className="hero-kicker"><Radar size={15}/> COMPUTER VISION · MEGADETECTOR + SPECIESNET</div>
            <h2>Every frame tells<br/>a wildlife story.</h2>
            <p>Review model-reported wildlife sightings, timestamps, and annotated footage for three target species.</p>
            <button type="button" className="hero-link" onClick={() => setActivePage('video')}>Start analysis <ArrowRight size={17}/></button>
          </div>
          <div className="hero-orbit" aria-hidden="true"><div className="orbit outer"/><div className="orbit middle"/><div className="orbit inner"/><div className="orbit-center"><ScanSearch size={74} strokeWidth={1}/></div><div className="orbit-point one"/><div className="orbit-point two"/><div className="orbit-point three"/></div>
          <div className="hero-footnote"><span className="tiny-line"/> VIDEO + LIVE CAMERA MONITORING <span className="tiny-line"/></div>
        </section>

        {!health && <div className="notice error-notice" role="alert"><CircleAlert size={19}/><div><strong>Backend connection unavailable</strong><span>{healthError || 'Checking API connection…'} Keep the FastAPI terminal running while you use this page.</span></div><button type="button" onClick={refreshHealth} className="notice-button">Retry</button></div>}

        {health && !health.pipeline_available && <div className="notice warning-notice"><Info size={20}/><div><strong>Video inspection is available; AI analysis is not currently available.</strong><span>The MegaDetector + SpeciesNet packages are not detected by the backend environment. Install the dependencies listed in <code>backend/requirements.txt</code>, then restart FastAPI.</span></div></div>}

        <section className="workspace-grid" id="workspace">
          <div className="card video-card">
            <PanelTitle eyebrow="01 / MEDIA WORKSPACE" title="Footage analyzer" action={<span className="ghost-chip"><Film size={14}/> Uploaded video</span>}/>
            <div className={`video-surface ${selectedFile ? 'with-media' : ''}`}>
              {shownUrl ? <video key={shownUrl} ref={videoRef} className="media-player" controls playsInline preload="metadata" src={shownUrl} onLoadedMetadata={() => {if(pendingSeek != null && videoRef.current){ videoRef.current.currentTime = pendingSeek; setPendingSeek(null); }}}/> : <div className="video-placeholder"><div className="placeholder-icon"><Video size={32}/></div><strong>No footage uploaded yet</strong><span>Choose a video to preview and inspect it here</span></div>}
              <div className="surface-label"><span className="rec-dot"/> {mode === 'annotated' && outputUrl ? 'ANNOTATED OUTPUT' : 'ORIGINAL FOOTAGE'}</div>
            </div>
            <div className="preview-switch" role="group" aria-label="Video preview selection"><button className={mode==='original'?'current':''} onClick={()=>setMode('original')} disabled={!selectedFile}><Film size={15}/> Original video</button><button className={mode==='annotated'?'current':''} onClick={()=>setMode('annotated')} disabled={!outputUrl}><ScanSearch size={15}/> Annotated result {outputUrl && <Check size={14}/>}</button></div>
            <div className="upload-divider"><span>UPLOAD FOOTAGE</span><span>MP4 · MOV · AVI · MKV</span></div>
            <div className={`dropzone ${isDragging?'drag-active':''} ${selectedFile?'has-file':''}`}
              role="button" tabIndex={0} onClick={()=>fileInputRef.current?.click()}
              onKeyDown={(e)=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();fileInputRef.current?.click();}}}
              onDragOver={(e)=>{e.preventDefault();setIsDragging(true)}}
              onDragLeave={(e)=>{e.preventDefault();setIsDragging(false)}}
              onDrop={(e)=>{e.preventDefault();setIsDragging(false);chooseFile(e.dataTransfer.files?.[0]);}}>
              <input ref={fileInputRef} type="file" accept=".mp4,.mov,.avi,.mkv,video/*" aria-label="Choose video file" onChange={(e)=>chooseFile(e.target.files?.[0])} hidden/>
              <div className="upload-icon">{selectedFile?<FileVideo size={24}/>:<CloudUpload size={24}/>}</div>
              <div className="drop-text"><strong>{selectedFile ? selectedFile.name : 'Drop your surveillance video here'}</strong><span>{selectedFile ? `${formatBytes(selectedFile.size)} · Click to change video` : 'or click to browse from your computer'}</span></div>
              <span className="browse-button">Browse files <ArrowRight size={14}/></span>
            </div>
            <p className="upload-footnote"><ShieldCheck size={14}/> Local processing. Maximum file size: 250 MiB. Inspection reads video metadata only.</p>
            <div className="action-row">
              <button className="secondary-button" disabled={!selectedFile || isInspecting || isSubmitting || running || !health} onClick={inspectVideo}><ScanSearch size={18}/>{isInspecting ? 'Inspecting…' : 'Inspect video'}</button>
              <button className="primary-button" disabled={!canRun} onClick={startDetection}>{isSubmitting ? <RefreshCw className="spin" size={18}/> : <Play size={18} fill="currentColor"/>}{isSubmitting ? 'Uploading…' : running ? 'Analysis in progress' : 'Run wildlife detection'}<ArrowRight size={17}/></button>
            </div>
            {running && <div className="progress-wrap" aria-live="polite"><div className="progress-top"><span><Activity size={15}/> {job.status === 'queued' ? 'Queued for analysis' : 'Analyzing video frames'}</span><strong>{job.progress ?? 0}%</strong></div><div className="progress-track"><span style={{width:`${Math.min(100, Math.max(0, job.progress || 0))}%`}}/></div><p>Keep the backend terminal running. Longer videos may take time on CPU.</p></div>}

            {running && liveAlerts.length > 0 && <div className="live-sightings-panel" aria-label="Sightings reported during analysis">
              <strong><BellRing size={16}/> Possible wildlife detected during analysis</strong>
              {liveAlerts.slice(-3).reverse().map(alert => <p key={alert.id}>
                <span>{alert.species}</span> at video time <b>{alert.video_timestamp}</b>
                {alert.detected_at && <small> · Alert at {new Date(alert.detected_at).toLocaleTimeString([], {hour: '2-digit', minute: '2-digit', second: '2-digit'})}</small>}
              </p>)}
              <small>Model predictions only · Video analysis is still running.</small>
            </div>}
            {message && <p className="inline-message success-message" role="status"><CheckCircle2 size={17}/>{message}</p>}
            {error && <p className="inline-message error-message" role="alert"><CircleAlert size={17}/>{error}</p>}
          </div>

          <div className="right-stack">
            <div className="card camera-card" id="camera-monitoring">
              <PanelTitle eyebrow="02 / LIVE SURVEILLANCE" title="Camera monitoring" action={<span className={`camera-state-chip ${cameraStatus.state === 'monitoring' ? 'is-live' : ''}`}><StatusDot active={cameraStatus.state === 'monitoring'} warn={cameraStatus.state === 'error'}/>{cameraStatus.state === 'monitoring' ? 'LIVE' : (cameraStatus.state || 'stopped').replaceAll('_', ' ')}</span>}/>
              <p className="camera-description">Connect an RTSP-enabled CCTV or network camera to monitor wildlife continuously.</p>
              <div className="camera-field">
                <label htmlFor="rtsp-url">RTSP CCTV stream URL</label>
                <input id="rtsp-url" type="password" autoComplete="off" placeholder="rtsp://camera-address:554/stream" value={rtspUrl} onChange={event => setRtspUrl(event.target.value)} disabled={['starting','loading_models','connecting','monitoring','stopping'].includes(cameraStatus.state)}/>
                <small>Enter the RTSP/RTSPS address supplied by your CCTV or NVR. Credentials are sent to the backend and are not displayed in the status panel.</small>
              </div>
              <div className="camera-actions">
                <button type="button" className="primary-button" onClick={startCameraMonitoring} disabled={!health?.pipeline_available || cameraBusy || ['starting','loading_models','connecting','monitoring','stopping'].includes(cameraStatus.state) || !rtspUrl.trim()}>
                  <Video size={17}/>{cameraBusy ? 'Please wait…' : 'Start monitoring'}<ArrowRight size={16}/>
                </button>
                <button type="button" className="secondary-button" onClick={stopCameraMonitoring} disabled={cameraBusy || !['starting','loading_models','connecting','monitoring','stopping'].includes(cameraStatus.state)}><Pause size={16}/> Stop</button>
              </div>
              <div className="camera-status-line" role="status"><StatusDot active={cameraStatus.state === 'monitoring'} warn={cameraStatus.state === 'error'}/><span>{cameraStatus.message || 'Camera monitoring is stopped.'}</span></div>
              {cameraError && <p className="inline-message error-message" role="alert"><CircleAlert size={16}/>{cameraError}</p>}
              {(cameraStatus.alerts || []).length > 0 && <div className="camera-alert-list">
                <strong><BellRing size={15}/> Recent live alerts</strong>
                {(cameraStatus.alerts || []).slice(-4).reverse().map(alert => <div className="camera-alert-item" key={alert.id}><span>{alert.species}</span><time>{alert.video_timestamp || 'Live'}</time></div>)}
                <small>Model predictions only · Review the camera footage to confirm sightings.</small>
              </div>}
            </div>
            <div className="card settings-card"><button className="settings-heading" onClick={()=>setShowSettings(v=>!v)} aria-expanded={showSettings}><div><p className="eyebrow muted">03 / CONFIGURATION</p><h2>Analysis settings</h2></div><ChevronDown size={19} className={showSettings?'':'collapsed'}/></button>
              {showSettings && <div className="settings-body"><div className="setting-row"><div><strong><Gauge size={16}/> Confidence threshold</strong><small>Minimum confidence required to show a box</small></div><span className="setting-value">{Math.round(confidence*100)}%</span></div><input className="range-input" type="range" min="0.10" max="0.95" step="0.05" value={confidence} onChange={e=>setConfidence(Number(e.target.value))} aria-label="Confidence threshold"/><div className="range-labels"><span>10% · More sensitive</span><span>95% · More selective</span></div><div className="setting-separator"/><div className="setting-row"><div><strong><Settings2 size={16}/> Sampling interval</strong><small>Time between analyzed video samples</small></div><span className="setting-value">{samplingInterval}s</span></div><div className="stride-options">{[1,2,3,4,5].map(n=><button key={n} className={samplingInterval===n?'chosen':''} onClick={()=>setSamplingInterval(n)} title={`Sample every ${n} second${n === 1 ? "" : "s"}`}>{n}</button>)}</div><div className="setting-help"><HelpCircle size={15}/><span>A shorter interval samples more frequently and may take longer. A longer interval is faster but may miss brief appearances.</span></div>
                <div className="setting-separator"/>
                <div className="setting-row"><div><strong><BellRing size={16}/> Wildlife detection buzzer</strong><small>Alert during uploaded-video analysis as soon as a possible animal is reported</small></div></div>
                <div className="alert-control-row">
                  <button type="button" className={`sound-toggle ${soundEnabled ? 'sound-toggle-on' : ''}`} aria-pressed={soundEnabled} onClick={() => {
                    if (soundEnabled) setSoundEnabled(false);
                    else { setSoundEnabled(true); void armAlertSound(); }
                  }}>
                    {soundEnabled ? <Volume2 size={16}/> : <VolumeX size={16}/>} {soundEnabled ? 'Sound on · Mute' : 'Sound off · Enable'}
                  </button>
                  <button type="button" className="sound-test" disabled={!soundEnabled} onClick={() => { void playAlertSound(); }}><BellRing size={15}/> Test buzzer</button>
                </div>
                {soundNotice && <p className="sound-notice" role="status">{soundNotice}</p>}
                <p className="alert-setting-hint">The warning is based on model predictions, not confirmed sightings. The alert does not include confidence scores.</p>
              </div>}
            </div>
          </div>
        </section>

        <section id="results" className="results-section">
          <div className="report-media-layout">
            <div className="card report-media-card">
              <PanelTitle eyebrow="ANALYSIS MEDIA" title={selectedFile?.name || 'Uploaded video'} action={<span className="mini-tag"><Film size={14}/> {finished ? 'Analysis complete' : 'Video preview'}</span>}/>
              <div className="report-video-frame">
                {(mode === 'annotated' && outputUrl) || originalUrl ? (
                  <video key={mode === 'annotated' && outputUrl ? outputUrl : originalUrl} ref={reportVideoRef} controls playsInline preload="metadata" src={mode === 'annotated' && outputUrl ? outputUrl : originalUrl} onLoadedMetadata={() => { if (pendingSeek != null && reportVideoRef.current) { reportVideoRef.current.currentTime = pendingSeek; setPendingSeek(null); } }}/>
                ) : <div className="report-video-empty"><FileVideo size={30}/><strong>No uploaded video available</strong><span>Upload and analyze a video to see it here.</span></div>}
              </div>
              <div className="report-media-footer">
                <div className="preview-switch" role="group" aria-label="Report video version"><button className={mode==='original'?'current':''} onClick={()=>setMode('original')} disabled={!selectedFile}><Film size={15}/> Original</button><button className={mode==='annotated'?'current':''} onClick={()=>setMode('annotated')} disabled={!outputUrl}><ScanSearch size={15}/> Annotated {outputUrl && <Check size={14}/>}</button></div>
                {selectedFile && <span>{formatBytes(selectedFile.size)} · {selectedFile.name}</span>}
              </div>
            </div>
            <div className="card report-summary-card">
              <PanelTitle eyebrow="REPORT SUMMARY" title="Wildlife analysis" action={finished ? <span className="result-ready"><CheckCircle2 size={14}/> Ready</span> : null}/>
              <p className="report-summary-copy">{finished ? 'The model analysis has completed. Review the annotated footage and model-reported wildlife events below.' : 'Your uploaded footage and analysis summary will appear here after processing.'}</p>
              <div className="report-summary-status"><StatusDot active={!!finished} warn={!!running}/><strong>{finished ? 'Analysis completed' : running ? 'Analysis in progress' : selectedFile ? 'Video selected' : 'Waiting for video'}</strong></div>
              {running && <div className="progress-wrap"><div className="progress-top"><span><Activity size={15}/> Analyzing video</span><strong>{job.progress ?? 0}%</strong></div><div className="progress-track"><span style={{width:`${Math.min(100, Math.max(0, job.progress || 0))}%`}}/></div></div>}
              {finished && <div className="report-summary-actions"><button type="button" onClick={()=>handleDownload(job.video_url, 'wildlife_annotated.mp4')}><ArrowDownToLine size={15}/> Annotated video</button><button type="button" onClick={()=>handleDownload(job.report_url, 'wildlife_detection_report.json')}><FileJson size={15}/> JSON report</button></div>}
            </div>
          </div>
          <div className="section-head"><div><p className="eyebrow">04 / INSIGHTS</p><h2>Wildlife analysis overview</h2><p>Video metadata and model-reported detections. The analysis reports target-species detections from sampled video frames.</p></div>{finished && <span className="result-ready"><CheckCircle2 size={15}/> Analysis complete</span>}</div>
          <div className="stats-grid">
            <MetricCard icon={Clock3} title="Video duration" value={formatDuration(result?.duration_seconds ?? inspection?.duration_seconds)} detail="Recorded footage length" shade="sage"/>
            <MetricCard icon={Film} title="Frames analyzed" value={formatNumber(result?.frames_analyzed)} detail={result ? `of ${formatNumber(result.total_frames)} frames` : 'Available after model inference'} shade="sand"/>
            <MetricCard icon={Radar} title="Individual animals (reviewed)" value={isVerifiedCount ? formatNumber(verifiedCount) : '—'} detail={isVerifiedCount ? 'Confirmed by video review' : result ? `${formatNumber(result.presence_event_count)} presence events · count not verified` : 'Review video to confirm number of animals'} shade="blue"/>
            <MetricCard icon={Gauge} title="Peak model confidence" value={formatPercent(result?.maximum_confidence)} detail="Not a measure of classification accuracy" shade="rose"/>
          </div>

          <section className="wildlife-species" aria-labelledby="wildlife-species-heading">
            <div className="species-section-heading">
              <div>
                <p className="eyebrow">05 / SPECIES MONITORING</p>
                <h3 id="wildlife-species-heading">Wildlife species overview</h3>
                <p>The application reports only these three target species. Detection results vary by footage quality.</p>
              </div>
              <span className="species-version">Three target species</span>
            </div>
            <div className="species-grid">
              {WILDLIFE_SPECIES.map((animal) => {
                const hasResult = result && result.events?.some(e => e.species === animal.label);
                return <div className={`species-tile ${hasResult ? 'species-tile-reported' : ''}`} key={animal.id}>
                  <div className="species-tile-top"><span className="species-symbol" aria-hidden="true">{animal.symbol}</span><span className={`species-chip ${hasResult ? 'species-chip-current' : ''}`}>{hasResult ? 'Detected' : 'Ready'}</span></div>
                  <strong className="species-name">{animal.label}</strong>
                  <span className="species-value">{hasResult ? 'Detected' : '—'}</span>
                  <span className="species-detail">{hasResult ? 'Reported by model' : 'Run a video to view results'}</span>
                </div>;
              })}
            </div>
            <p className="species-disclaimer"><Info size={15} aria-hidden="true"/> Tracker IDs are not unique animal identities. An animal may be tracked multiple times. Confirm the count by reviewing the video.</p>

            {finished && <div className="count-review-panel">
              <div className="count-review-copy">
                <strong>Confirm animals in this video</strong>
                <p>After reviewing the original and annotated video, enter the number of distinct animals you actually saw. For example, if the same leopard appears multiple times, count it once. This is a human-reviewed value, not an automatic AI prediction.</p>
                <small>Diagnostics: {formatNumber(result.presence_event_count)} presence events · up to {formatNumber(result.max_simultaneous_animals)} raw boxes in a frame.</small>
              </div>
              <div className="count-review-form">
                <label htmlFor="reviewed-animal-count">Reviewed animal count</label>
                <div>
                  <input id="reviewed-animal-count" type="number" min="0" max="10000" step="1" placeholder="e.g. 1" value={reviewedAnimalCount} onChange={event => setReviewedAnimalCount(event.target.value)}/>
                  <button type="button" disabled={isSavingReviewedCount || !reviewedAnimalCount.trim()} onClick={saveReviewedCount}>{isSavingReviewedCount ? 'Saving…' : 'Confirm count'}</button>
                </div>
                {isVerifiedCount && <small className="count-verified-indicator"><CheckCircle2 size={14}/> Saved: {formatNumber(verifiedCount)} human-reviewed animal{verifiedCount === 1 ? '' : 's'}</small>}
              </div>
            </div>}
          </section>

          <div className="detail-grid">
            <div className="card metadata-card">
              <PanelTitle eyebrow="FILE INFORMATION" title="Video properties" action={<span className="mini-tag"><HardDrive size={14}/> OpenCV</span>}/>
              <div className="metadata-list">
                <DataRow label="Filename" value={selectedFile?.name||'—'}/>
                <DataRow label="Resolution" value={result?.resolution ?? (inspection ? `${inspection.width} × ${inspection.height}`:'—')}/>
                <DataRow label="Frame rate" value={inspection ? `${inspection.fps} FPS` : (result ? `${result.fps} FPS`:'—')}/>
                <DataRow label="Total frames" value={formatNumber(result?.total_frames??inspection?.total_frames)}/>
                <DataRow label="Video size" value={selectedFile?formatBytes(selectedFile.size):'—'}/>
                <DataRow label="First detection" value={result?.first_detection_timestamp||'—'}/>
              </div>
              {!inspection && !result && <div className="metadata-hint"><FileVideo size={17}/> Inspect a video to populate technical details.</div>}
            </div>
            <div className="card timeline-card">
              <PanelTitle eyebrow="WILDLIFE SIGHTINGS" title="Detection timeline" action={<span className="mini-tag"><Activity size={14}/> Event log</span>}/>
              {result?.events?.length ?
                <div className="event-list">
                  {result.events.map((event,index)=>
                    <button onClick={()=>goToEvent(event)} className="event-item" key={`${event.start_seconds}-${index}`}>
                      <span className="event-number">{String(index+1).padStart(2,'0')}</span>
                      <div className="event-main">
                        <strong>Model-reported {event.species} presence</strong>
                        <span>{event.start_timestamp} — {event.end_timestamp}</span>
                      </div>
                      <div className="event-tail">
                        <strong>{formatPercent(event.max_confidence)}</strong>
                        <small>Confidence</small>
                      </div>
                      <Play size={16}/>
                    </button>
                  )}
                </div>
                :
                <div className="empty-timeline">
                  <div className="timeline-graphic"><span/><span/><span/><span/><span/><span/><span/><span/><span/><span/><span/></div>
                  <Radar size={25}/>
                  <strong>{result ? 'No wildlife detections reported' : 'No detection events yet'}</strong>
                  <p>{result?'No wildlife detections met the threshold. This does not prove the video contains no wildlife.':'Detection timestamps will appear here after you run a model analysis.'}</p>
                </div>}
            </div>
          </div>

          {finished &&
            <div className="export-card">
              <div className="export-icon"><CheckCircle2 size={25}/></div>
              <div><strong>Video analysis complete</strong><p>Export the annotated MP4 and JSON report. The animal total is human-verified only if you confirmed it above; presence events remain model predictions.</p></div>
              <div className="export-actions">
                <button onClick={()=>handleDownload(job.video_url, 'wildlife_annotated.mp4')}><ArrowDownToLine size={16}/> Annotated video</button>
                <button onClick={()=>handleDownload(job.report_url, 'wildlife_detection_report.json')}><FileJson size={16}/> JSON report</button>
              </div>
            </div>
          }
        </section>

        {wildlifeWarning && <div className="wildlife-alert-toast" role="alert" aria-live="assertive">
          <div className="wildlife-alert-icon"><BellRing size={24}/></div>
          <div className="wildlife-alert-copy"><strong>Possible {wildlifeWarning.species.toLowerCase()} detected!</strong>
            <span>Video timestamp: <b>{wildlifeWarning.timestamp}</b></span>
            {wildlifeWarning.receivedAt && <span>Alert time: {new Date(wildlifeWarning.receivedAt).toLocaleTimeString([], {hour: '2-digit', minute: '2-digit', second: '2-digit'})}</span>}
            <small>{wildlifeWarning.source === 'live_camera' ? 'Detected by live camera monitoring' : wildlifeWarning.duringAnalysis ? 'Detected during video analysis' : 'Detected in completed analysis'} · Model prediction; review footage to confirm.</small>
          </div>
          <button type="button" className="wildlife-alert-dismiss" aria-label="Dismiss wildlife alert" onClick={() => setWildlifeWarning(null)}><X size={18}/></button>
        </div>}

        <footer className="app-footer">
          <div><ScanSearch size={17}/> WILDLIFEWATCH <span className="foot-divider"/> Video detection prototype</div>
          <p>Track IDs are fragments, not individual animal identities. Only reviewed counts are reported as unique animals.</p>
        </footer>
      </div>
    </main>
  </div>;
}

function MetricCard({ icon: Icon, title, value, detail, shade }) {
  return <div className="metric-card"><div className={`metric-icon ${shade}`}><Icon size={19}/></div><p>{title}</p><strong>{value}</strong><small>{detail}</small></div>;
}
function DataRow({ label, value }) {
  return <div className="data-row"><span>{label}</span><strong title={String(value)}>{value}</strong></div>;
}

export default App;