import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext.jsx';
import { SkeletonList } from './States.jsx';

export function ProtectedRoute() {
  const { token, status } = useAuth();
  const location = useLocation();

  if (status === 'loading') return <main className="page-wrap"><SkeletonList rows={2} /></main>;
  if (!token) return <Navigate to="/login" replace state={{ from: location }} />;
  return <Outlet />;
}

export function AdminRoute() {
  const { user, status } = useAuth();
  if (status === 'loading') return <main className="page-wrap"><SkeletonList rows={2} /></main>;
  if (user?.role !== 'admin') return <Navigate to="/events" replace />;
  return <Outlet />;
}