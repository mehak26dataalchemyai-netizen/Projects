import { Routes, Route, Link, useLocation } from 'react-router-dom';
import { Home, UserCheck, ShieldAlert, Settings } from 'lucide-react';
import DashboardOverview from './pages/DashboardOverview';
import WorkforceRoster from './pages/WorkforceRoster';
import './App.css';

function App() {
  const location = useLocation();

  return (
    <div className="layout">
      {/* Sidebar Navigation */}
      <aside className="sidebar">
        <div className="sidebar-brand">
          <ShieldAlert size={28} color="#3b82f6" />
          <h2>GigGuard AI</h2>
        </div>
        <nav className="sidebar-nav">
          <Link to="/" className={location.pathname === '/' ? 'active' : ''}>
            <Home size={20} /> Dashboard
          </Link>
          <Link to="/roster" className={location.pathname === '/roster' ? 'active' : ''}>
            <UserCheck size={20} /> AI Workforce Investigation
          </Link>
        </nav>
      </aside>

      {/* Main Content Area */}
      <main className="main-content">
        <Routes>
          <Route path="/" element={<DashboardOverview />} />
          <Route path="/roster" element={<WorkforceRoster />} />
        </Routes>
      </main>
    </div>
  );
}

export default App;
