import { AnimatePresence, motion, useReducedMotion } from 'motion/react';
import { TicketCheck, CalendarDays, ClipboardList, LogOut, Settings2 } from 'lucide-react';
import {
  BrowserRouter,
  Link,
  Navigate,
  NavLink,
  Outlet,
  Route,
  Routes,
  useLocation,
  useNavigate,
  useOutlet,
} from 'react-router-dom';
import { AdminRoute, ProtectedRoute } from './components/ProtectedRoute.jsx';
import { ToastProvider } from './components/ToastProvider.jsx';
import { AuthProvider, useAuth } from './context/AuthContext.jsx';
import { AdminPage } from './pages/AdminPage.jsx';
import { BookingsPage } from './pages/BookingsPage.jsx';
import { EventsPage } from './pages/EventsPage.jsx';
import { LoginPage } from './pages/LoginPage.jsx';
import { RegisterPage } from './pages/RegisterPage.jsx';

function AppLayout() {
  const { user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const outlet = useOutlet();
  const reduceMotion = useReducedMotion();

  function signOut() {
    logout();
    navigate('/login', { replace: true });
  }

  return (
    <div className="app-shell">
      <header className="site-header">
        <Link className="wordmark" to="/events" aria-label="Ticket Office, events">
          <TicketCheck size={23} strokeWidth={1.8} aria-hidden="true" />
          <span>Ticket Office</span>
        </Link>
        <nav className="primary-nav" aria-label="Main navigation">
          <NavLink to="/events" className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}>
            <CalendarDays size={16} aria-hidden="true" /> Events
          </NavLink>
          <NavLink to="/bookings" className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}>
            <ClipboardList size={16} aria-hidden="true" /> My bookings
          </NavLink>
          {user?.role === 'admin' && (
            <NavLink to="/admin" className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}>
              <Settings2 size={16} aria-hidden="true" /> Admin
            </NavLink>
          )}
        </nav>
        <div className="header-user">
          <span className="user-name">{user?.name}</span>
          <button className="icon-button signout-button" onClick={signOut} aria-label="Sign out" title="Sign out">
            <LogOut size={17} aria-hidden="true" />
          </button>
        </div>
      </header>
      <AnimatePresence mode="wait" initial={false}>
        <motion.main
          className="route-content"
          key={location.pathname}
          initial={reduceMotion ? false : { opacity: 0, y: 7 }}
          animate={{ opacity: 1, y: 0 }}
          exit={reduceMotion ? undefined : { opacity: 0, y: -4 }}
          transition={{ duration: reduceMotion ? 0 : 0.2, ease: 'easeOut' }}
        >
          {outlet || <Outlet />}
        </motion.main>
      </AnimatePresence>
      <footer className="site-footer">
        <span>Ticket Office</span>
        <span>Events, booked.</span>
      </footer>
    </div>
  );
}

function RouteTree() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route element={<ProtectedRoute />}>
        <Route element={<AppLayout />}>
          <Route index element={<Navigate to="/events" replace />} />
          <Route path="/events" element={<EventsPage />} />
          <Route path="/bookings" element={<BookingsPage />} />
          <Route element={<AdminRoute />}>
            <Route path="/admin" element={<AdminPage />} />
          </Route>
        </Route>
      </Route>
      <Route path="*" element={<Navigate to="/events" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <ToastProvider>
          <RouteTree />
        </ToastProvider>
      </AuthProvider>
    </BrowserRouter>
  );
}