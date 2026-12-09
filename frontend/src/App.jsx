import { useEffect, useState } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import Navbar from './components/layout/Navbar/Navbar';
import Footer from './components/layout/Footer/Footer';
import Home from './pages/Home/Home';
import Converter from './pages/Converter/Converter';
import Features from './pages/Features/Features';
import Tools from './pages/Tools/Tools';
import History from './pages/History/History';
import ApiDocs from './pages/ApiDocs/ApiDocs';
import { getStoredTheme, setStoredTheme } from './utils/helpers';

export default function App() {
  const [theme, setTheme] = useState(() => getStoredTheme());

  useEffect(() => {
    setStoredTheme(theme);
  }, [theme]);

  const toggleTheme = () => {
    setTheme((prev) => (prev === 'dark' ? 'light' : 'dark'));
  };

  return (
    <Router>
      <div className="app-container">
        <Navbar theme={theme} onToggleTheme={toggleTheme} />

        <main className="main-content">
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/convert" element={<Converter />} />
            <Route path="/convert/:source/:target" element={<Converter />} />
            <Route path="/batch" element={<Converter defaultTab="batch" />} />
            <Route path="/tools" element={<Tools />} />
            <Route path="/tools/:toolId" element={<Tools />} />
            <Route path="/features" element={<Features />} />
            <Route path="/history" element={<History />} />
            <Route path="/api-docs" element={<ApiDocs />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </main>

        <Footer />
      </div>
    </Router>
  );
}
