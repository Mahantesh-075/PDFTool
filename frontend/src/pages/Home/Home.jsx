import { Link } from 'react-router-dom';
import {
  ArrowRight, FileText, Image, Layout, FileSpreadsheet,
  Lock, Share2, Layers, ShieldCheck, Search, Eye,
  Archive, Cpu, Terminal, Scissors, RotateCw, Stamp, Music, Hash,
} from 'lucide-react';
import './Home.css';

const POPULAR_CONVERSIONS = [
  { id: 'p1',  title: 'PDF to Word',       source: 'pdf',  target: 'docx', icon: <FileText size={20} /> },
  { id: 'p2',  title: 'PDF to PowerPoint', source: 'pdf',  target: 'pptx', icon: <Layout size={20} /> },
  { id: 'p3',  title: 'PDF to Excel',      source: 'pdf',  target: 'xlsx', icon: <FileSpreadsheet size={20} /> },
  { id: 'p4',  title: 'Word to PDF',       source: 'docx', target: 'pdf',  icon: <FileText size={20} /> },
  { id: 'p5',  title: 'PowerPoint to PDF', source: 'pptx', target: 'pdf',  icon: <Layout size={20} /> },
  { id: 'p6',  title: 'Excel to PDF',      source: 'xlsx', target: 'pdf',  icon: <FileSpreadsheet size={20} /> },
  { id: 'p7',  title: 'PDF to JPG',        source: 'pdf',  target: 'jpg',  icon: <Image size={20} /> },
  { id: 'p8',  title: 'JPG to PDF',        source: 'jpg',  target: 'pdf',  icon: <Image size={20} /> },
  { id: 'p9',  title: 'HTML to PDF',       source: 'html', target: 'pdf',  icon: <Terminal size={20} /> },
  { id: 'p10', title: 'Markdown to PDF',   source: 'md',   target: 'pdf',  icon: <FileText size={20} /> },
  { id: 'p11', title: 'PDF to Text',       source: 'pdf',  target: 'txt',  icon: <FileText size={20} /> },
  { id: 'p12', title: 'PDF to PNG',        source: 'pdf',  target: 'png',  icon: <Image size={20} /> },
  { id: 'p13', title: 'PNG to JPG',        source: 'png',  target: 'jpg',  icon: <Image size={20} /> },
  { id: 'p14', title: 'CSV to Excel',      source: 'csv',  target: 'xlsx', icon: <FileSpreadsheet size={20} /> },
  { id: 'p15', title: 'Text to PDF',       source: 'txt',  target: 'pdf',  icon: <FileText size={20} /> },
];

const POWER_FEATURES = [
  { id: 'f1',  title: 'Batch Conversion',   to: '/batch',            icon: <Layers size={24} /> },
  { id: 'f2',  title: 'Merge PDFs',         to: '/tools/merge',      icon: <Layers size={24} /> },
  { id: 'f3',  title: 'Split Pages',        to: '/tools/split',      icon: <Scissors size={24} /> },
  { id: 'f4',  title: 'Compress PDF',       to: '/tools/compress',   icon: <Archive size={24} /> },
  { id: 'f5',  title: 'Password Protect',   to: '/tools/protect',    icon: <Lock size={24} /> },
  { id: 'f6',  title: 'Rotate Pages',       to: '/tools/rotate',     icon: <RotateCw size={24} /> },
  { id: 'f7',  title: 'Add Watermark',      to: '/tools/watermark',  icon: <Stamp size={24} /> },
  { id: 'f8',  title: 'Text / OCR Extract', to: '/tools/ocr',        icon: <Search size={24} /> },
  { id: 'f9',  title: 'PDF Inspector',      to: '/tools/inspect',       icon: <Eye size={24} /> },
  { id: 'f10', title: 'Add Page Numbers',   to: '/tools/page-numbers',  icon: <Hash size={24} /> },
  { id: 'f11', title: 'Video / Link → MP3', to: '/tools/video-to-mp3',  icon: <Music size={24} /> },
  { id: 'f12', title: 'REST API Access',    to: '/api-docs',            icon: <Cpu size={24} /> },
];

export default function Home() {
  return (
    <div className="home-page">
      <section className="hero-section">
        <span className="hero-pill">Open Source · 25+ Format Pathways · Zero Sign-Up</span>
        <h1 className="hero-title">Convert Any Document. <br /> Instantly.</h1>
        <p className="hero-subtitle">
          Transform PDFs, Word, Excel, PowerPoint, Markdown, HTML, CSV, and Images with zero friction.
          Built for speed, engineered for precision.
        </p>
        <div className="hero-actions">
          <Link to="/convert" className="btn btn-primary hero-cta">
            Start Converting
          </Link>
          <Link to="/tools" className="btn btn-outline hero-cta">
            PDF Power Tools
          </Link>
          <Link to="/api-docs" className="btn btn-outline hero-cta">
            API Docs
          </Link>
        </div>

        <div className="hero-floating-icons">
          <FileText size={24} />
          <FileSpreadsheet size={24} />
          <Layout size={24} />
          <Image size={24} />
          <ShieldCheck size={24} />
          <Share2 size={24} />
        </div>
      </section>

      <section className="conversions-section">
        <div className="section-header-row">
          <h2 className="section-title">Popular Conversions</h2>
          <Link to="/convert" className="section-view-all">
            View all pathways <ArrowRight size={16} />
          </Link>
        </div>
        <div className="conversion-grid">
          {POPULAR_CONVERSIONS.map((conv) => (
            <Link to={`/convert/${conv.source}/${conv.target}`} key={conv.id} className="conversion-card">
              <div className="conversion-icons">
                <span className="icon-source">{conv.icon}</span>
                <ArrowRight size={14} className="icon-arrow" />
                <span className="icon-target">{conv.icon}</span>
              </div>
              <h3 className="conversion-card-title">{conv.title}</h3>
              <p className="conversion-card-desc">
                {`Convert ${conv.source.toUpperCase()} files into high-quality ${conv.target.toUpperCase()} format instantly.`}
              </p>
            </Link>
          ))}
        </div>
      </section>

      <section className="power-features-section">
        <div className="section-header-row">
          <h2 className="section-title">Power Features</h2>
          <Link to="/tools" className="section-view-all">
            Open PDF Toolkit <ArrowRight size={16} />
          </Link>
        </div>
        <div className="power-grid">
          {POWER_FEATURES.map((feature) => (
            <Link key={feature.id} to={feature.to} className="power-card">
              <div className="power-icon">{feature.icon}</div>
              <h3 className="power-title">{feature.title}</h3>
            </Link>
          ))}
        </div>
      </section>
    </div>
  );
}
