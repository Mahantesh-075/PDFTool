import { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { Moon, Sun } from 'lucide-react';
import './Navbar.css';

const NAV_LINKS = [
  { path: '/', label: 'Home' },
  { path: '/convert', label: 'Convert' },
  { path: '/batch', label: 'Batch' },
  { path: '/tools', label: 'PDF Tools' },
  { path: '/history', label: 'History' },
  { path: '/features', label: 'Features' },
  { path: '/api-docs', label: 'API' },
];

export default function Navbar({ theme = 'dark', onToggleTheme }) {
  const location = useLocation();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const toggleMobile = () => setMobileOpen((prev) => !prev);
  const closeMobile = () => setMobileOpen(false);

  const isActive = (path) => {
    if (path === '/') return location.pathname === '/';
    return location.pathname === path || location.pathname.startsWith(`${path}/`);
  };

  return (
    <>
      <header className="navbar">
        <Link to="/" className="navbar__logo" onClick={closeMobile}>
          <span className="navbar__logo-pdf">PDF</span>
          <span className="navbar__logo-tool">tool</span>
          <span className="navbar__logo-diamond" />
        </Link>

        <nav className="navbar__nav-wrapper">
          <ul className="navbar__nav">
            {NAV_LINKS.map((link) => (
              <li key={link.path}>
                <Link
                  to={link.path}
                  className={`navbar__link ${isActive(link.path) ? 'navbar__link--active' : ''}`}
                >
                  {link.label}
                </Link>
              </li>
            ))}
          </ul>
        </nav>

        <div className="navbar__actions">
          {onToggleTheme && (
            <button
              type="button"
              className="navbar__theme-btn"
              onClick={onToggleTheme}
              aria-label={`Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`}
              title={`Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`}
            >
              {theme === 'dark' ? <Sun size={18} /> : <Moon size={18} />}
            </button>
          )}

          <button
            type="button"
            className="navbar__cta-premium"
            onClick={() => navigate('/convert')}
          >
            Get Started
          </button>

          <button
            type="button"
            className="navbar__hamburger"
            onClick={toggleMobile}
            aria-label="Toggle menu"
          >
            <span className="navbar__hamburger-line" />
            <span className="navbar__hamburger-line" />
            <span className="navbar__hamburger-line" />
          </button>
        </div>
      </header>

      <div className={`navbar__mobile-menu ${mobileOpen ? 'is-open' : ''}`}>
        {NAV_LINKS.map((link) => (
          <Link
            key={link.path}
            to={link.path}
            className={`navbar__mobile-link ${isActive(link.path) ? 'navbar__mobile-link--active' : ''}`}
            onClick={closeMobile}
          >
            {link.label}
          </Link>
        ))}
        <button
          type="button"
          className="navbar__cta-premium"
          style={{ marginTop: 'auto', width: '100%', borderRadius: '8px' }}
          onClick={() => {
            navigate('/convert');
            closeMobile();
          }}
        >
          Get Started
        </button>
      </div>
    </>
  );
}
