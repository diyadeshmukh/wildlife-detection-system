import React, { useState } from 'react';
import {
  ArrowRight, ScanSearch, Menu, X, ShieldCheck, Video, BrainCircuit,
  Leaf, Github, Cpu, Database, Code2, Eye, Activity, ChevronDown
} from 'lucide-react';

const species = [
  { name: 'Leopard', scientific: 'Panthera pardus', mark: '🐆', tone: 'leopard' },
  { name: 'Striped Hyena', scientific: 'Hyaena hyaena', mark: '🐾', tone: 'hyena' },
  { name: 'Wild Boar', scientific: 'Sus scrofa', mark: '🐗', tone: 'boar' },
];

const technologies = [
  { icon: BrainCircuit, name: 'MegaDetector', detail: 'Pretrained wildlife detection model for locating animals in camera-trap and field footage.' },
  { icon: Eye, name: 'SpeciesNet', detail: 'Species classification pipeline used to identify supported wildlife categories.' },
  { icon: Code2, name: 'React', detail: 'Responsive web interface for video submission, analysis status and results review.' },
  { icon: Cpu, name: 'FastAPI', detail: 'Python API layer for authentication, video processing and analysis jobs.' },
  { icon: Video, name: 'OpenCV', detail: 'Video metadata inspection, frame handling and annotated output rendering.' },
  { icon: Database, name: 'SQLite', detail: 'Local application storage for user accounts and session-related data.' },
];

export default function LandingPage({ onDashboard, onRegister }) {
  const [menuOpen, setMenuOpen] = useState(false);
  const closeMenu = () => setMenuOpen(false);
  const goDashboard = () => { closeMenu(); onDashboard(); };
  const goRegister = () => { closeMenu(); onRegister(); };

  return <div className="ww-site">
    <header className="ww-nav">
      <a className="ww-brand" href="#home" onClick={closeMenu}>
        <span className="ww-brand-icon"><ScanSearch size={23}/></span>
        <span>Wildlife<strong>Watch</strong><small>WILDLIFE INTELLIGENCE</small></span>
      </a>
      <button className="ww-menu-toggle" aria-label={menuOpen ? 'Close menu' : 'Open menu'} onClick={() => setMenuOpen(v => !v)}>
        {menuOpen ? <X/> : <Menu/>}
      </button>
      <nav className={menuOpen ? 'ww-nav-links open' : 'ww-nav-links'} aria-label="Main navigation">
        <a href="#about" onClick={closeMenu}>About</a>
        <a href="#team" onClick={closeMenu}>Team</a>
        <a href="#technologies" onClick={closeMenu}>Technologies</a>
        <button className="ww-nav-dashboard" onClick={goDashboard}>Dashboard <ArrowRight size={16}/></button>
      </nav>
    </header>

    <main>
      <section className="ww-hero" id="home">
        <div className="ww-hero-backdrop" aria-hidden="true"/>
        <div className="ww-hero-inner">
          <div className="ww-hero-copy">
            <span className="ww-kicker"><span/> TECHNOLOGY FOR WILDLIFE CONSERVATION</span>
            <h1>See the wild.<br/><em>Understand</em> its presence.</h1>
            <p>WildlifeWatch helps review wildlife footage with AI-assisted detection and species classification, bringing important sightings into one focused workspace.</p>
            <div className="ww-hero-actions">
              <button className="ww-primary-cta" onClick={goDashboard}>Explore dashboard <ArrowRight size={18}/></button>
              <a className="ww-secondary-cta" href="#about">Discover the project <ChevronDown size={17}/></a>
            </div>
            <div className="ww-hero-note"><ShieldCheck size={16}/> Video-based analysis · Human review encouraged</div>
          </div>
          <div className="ww-hero-visual">
            <div className="ww-image-frame">
              <img src="https://images.unsplash.com/photo-1546182990-dffeafbe841d?auto=format&fit=crop&w=1200&q=85" alt="Leopard resting in its natural habitat"/>
              <div className="ww-image-shade"/>
              <div className="ww-scan-corner top-left"/><div className="ww-scan-corner top-right"/>
              <div className="ww-scan-corner bottom-left"/><div className="ww-scan-corner bottom-right"/>
              <div className="ww-image-label"><span className="ww-live-dot"/> WILDLIFE IN FOCUS</div>
              <div className="ww-image-caption"><span>OBSERVE · IDENTIFY · REVIEW</span><strong>Every sighting matters.</strong></div>
            </div>
            <div className="ww-floating-chip"><ScanSearch size={17}/><span><strong>AI-assisted</strong><small>Footage analysis</small></span></div>
            <div className="ww-hero-orbit" aria-hidden="true"/>
          </div>
        </div>
        <div className="ww-hero-bottom"><span>FIELD-INSPIRED TECHNOLOGY</span><span>01 — 03</span></div>
      </section>

      <section className="ww-species-strip" aria-label="Target wildlife">
        <div><span className="ww-section-overline">FOCUS SPECIES</span><strong>Monitoring selected wildlife</strong></div>
        {species.map(item => <div className="ww-species-mini" key={item.name}><span>{item.mark}</span><div><strong>{item.name}</strong><small>{item.scientific}</small></div></div>)}
      </section>

      <section className="ww-section ww-about" id="about">
        <div className="ww-section-heading">
          <span className="ww-section-overline">ABOUT WILDLIFEWATCH</span>
          <h2>Technology that helps<br/><em>make sightings visible.</em></h2>
        </div>
        <div className="ww-about-copy">
          <p>WildlifeWatch is a video-based wildlife monitoring project designed to assist with reviewing recorded footage. Its workflow combines pretrained computer-vision models with a simple analysis interface.</p>
          <p>Users can upload supported video files, run an analysis, inspect model-reported events and review annotated footage. Results are intended to support observation—not replace expert judgement or field verification.</p>
          <a href="#technologies" className="ww-text-link">Explore the technology <ArrowRight size={17}/></a>
        </div>
      </section>

      <section className="ww-method">
        <div className="ww-method-heading"><span className="ww-section-overline">HOW IT WORKS</span><h2>From footage to a<br/><em>reviewable sighting.</em></h2></div>
        <div className="ww-steps">
          <article><span>01</span><Video/><h3>Upload footage</h3><p>Select a supported recorded video and inspect its basic metadata.</p></article>
          <article><span>02</span><BrainCircuit/><h3>Run AI analysis</h3><p>Pretrained detection and classification models process sampled video frames.</p></article>
          <article><span>03</span><Activity/><h3>Review results</h3><p>Explore reported events, timestamps, annotated footage and the generated report.</p></article>
        </div>
      </section>

      <section className="ww-section ww-tech" id="technologies">
        <div className="ww-tech-heading"><div><span className="ww-section-overline">THE TECHNOLOGY</span><h2>A practical stack for<br/><em>wildlife video analysis.</em></h2></div><p>The current integration uses pretrained models rather than relying on a newly trained custom detector.</p></div>
        <div className="ww-tech-grid">
          {technologies.map(({icon: Icon, name, detail}, i) => <article className="ww-tech-card" key={name}><span className="ww-tech-index">0{i+1}</span><span className="ww-tech-icon"><Icon size={22}/></span><h3>{name}</h3><p>{detail}</p></article>)}
        </div>
      </section>

      <section className="ww-team" id="team">
        <div className="ww-team-inner">
          <div><span className="ww-section-overline">THE PEOPLE BEHIND THE PROJECT</span><h2>Built through curiosity,<br/><em>research and collaboration.</em></h2></div>
          <div className="ww-team-copy"><p>WildlifeWatch is developed as a collaborative project bringing together software development, computer vision and an interest in wildlife monitoring.</p><p>Team member names and individual roles can be added here once the final project credits are confirmed.</p><button className="ww-outline-cta" onClick={goRegister}>Get started <ArrowRight size={17}/></button></div>
        </div>
      </section>

      <section className="ww-final-cta">
        <div><span className="ww-section-overline">WILDLIFEWATCH WORKSPACE</span><h2>Ready to explore<br/>the analysis dashboard?</h2><p>Sign in to upload footage and review wildlife detection results.</p></div>
        <button className="ww-primary-cta" onClick={goDashboard}>Open dashboard <ArrowRight size={18}/></button>
      </section>
    </main>

    <footer className="ww-footer">
      <a className="ww-brand ww-footer-brand" href="#home"><span className="ww-brand-icon"><ScanSearch size={22}/></span><span>Wildlife<strong>Watch</strong><small>WILDLIFE INTELLIGENCE</small></span></a>
      <p>Video-based wildlife monitoring prototype. Model outputs should be reviewed and verified.</p>
      <a href="#home">Back to top ↑</a>
    </footer>
  </div>;
}
