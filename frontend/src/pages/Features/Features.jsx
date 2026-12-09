import { Link } from 'react-router-dom';
import {
  FileText, Layout, FileSpreadsheet, Image as ImageIcon,
  Terminal, ShieldCheck, Archive, Lock, Unlock, Scissors,
  RotateCw, Stamp, ScanText, Eye, Layers, Images, ArrowRight, Hash, Music,
} from 'lucide-react';
import { CONVERSION_PATHWAYS, POWER_TOOLS } from '../../utils/formats';
import './Features.css';

const TOOL_ICONS = {
  merge: <Layers size={22} />,
  split: <Scissors size={22} />,
  compress: <Archive size={22} />,
  protect: <Lock size={22} />,
  unlock: <Unlock size={22} />,
  rotate: <RotateCw size={22} />,
  watermark: <Stamp size={22} />,
  ocr: <ScanText size={22} />,
  'images-to-pdf': <Images size={22} />,
  inspect: <Eye size={22} />,
  'page-numbers': <Hash size={22} />,
  'video-to-mp3': <Music size={22} />,
};

const getPathwayIcon = (source, target) => {
  if (target === 'mp3' || ['mp4', 'mkv', 'mov', 'avi', 'webm', 'wav', 'm4a'].includes(source)) {
    return <Music size={22} />;
  }
  if (source === 'xlsx' || target === 'xlsx' || source === 'csv' || target === 'csv') {
    return <FileSpreadsheet size={22} />;
  }
  if (source === 'pptx' || target === 'pptx') return <Layout size={22} />;
  if (['png', 'jpg', 'jpeg', 'webp', 'svg'].includes(source) || ['png', 'jpg', 'jpeg', 'webp', 'svg'].includes(target)) {
    return <ImageIcon size={22} />;
  }
  if (['html', 'md', 'txt'].includes(source) || ['html', 'txt'].includes(target)) {
    return <Terminal size={22} />;
  }
  return <FileText size={22} />;
};

export default function Features() {
  return (
    <div className="features-page">
      <div className="features-header">
        <h1 className="features-title">PDF Power Tools &amp; Conversions</h1>
        <p className="features-subtitle">
          Everything you need for fast document conversion, PDF manipulation, and automation.
        </p>
      </div>

      <section className="features-section-block">
        <h2 className="features-section-heading">PDF Power Toolkit</h2>
        <div className="features-grid">
          {POWER_TOOLS.map((tool) => (
            <Link key={tool.id} to={`/tools/${tool.id}`} className="feature-card">
              <div className="feature-card-top">
                <div className="feature-icon">{TOOL_ICONS[tool.id] || <ShieldCheck size={22} />}</div>
                <span className="badge">{tool.badge}</span>
              </div>
              <h3 className="feature-card-title">{tool.label}</h3>
              <p className="feature-card-desc">{tool.description}</p>
              <span className="feature-card-link">
                Open Tool <ArrowRight size={14} />
              </span>
            </Link>
          ))}
        </div>
      </section>

      <section className="features-section-block">
        <h2 className="features-section-heading">All Conversion Pathways ({CONVERSION_PATHWAYS.length})</h2>
        <div className="features-grid">
          {CONVERSION_PATHWAYS.map((pathway) => (
            <Link
              key={`${pathway.source}-${pathway.target}`}
              to={`/convert/${pathway.source}/${pathway.target}`}
              className="feature-card"
            >
              <div className="feature-card-top">
                <div className="feature-icon">{getPathwayIcon(pathway.source, pathway.target)}</div>
                <span className="badge badge--outline">
                  {pathway.source.toUpperCase()} → {pathway.target.toUpperCase()}
                </span>
              </div>
              <h3 className="feature-card-title">{pathway.title}</h3>
              <p className="feature-card-desc">{pathway.desc}</p>
              <span className="feature-card-link">
                Convert Now <ArrowRight size={14} />
              </span>
            </Link>
          ))}
        </div>
      </section>

      <div className="features-cta">
        <h2 className="cta-title">Ready to supercharge your workflow?</h2>
        <Link to="/convert" className="btn btn-primary cta-btn">
          Start Converting for Free
        </Link>
        <p className="cta-note">No signup required · 50 MB max per file · Automatic 1-hour cleanup</p>
      </div>
    </div>
  );
}
