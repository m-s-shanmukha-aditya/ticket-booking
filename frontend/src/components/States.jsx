import { motion, useReducedMotion } from 'motion/react';
import { SearchX } from 'lucide-react';

export function SkeletonList({ rows = 3 }) {
  return (
    <div className="skeleton-list" aria-label="Loading">
      {Array.from({ length: rows }, (_, index) => (
        <div className="event-skeleton" key={index} aria-hidden="true">
          <div className="skeleton-date" />
          <div className="skeleton-copy">
            <div className="skeleton-line short" />
            <div className="skeleton-line long" />
            <div className="skeleton-line medium" />
          </div>
        </div>
      ))}
    </div>
  );
}

export function EmptyState({ title, detail }) {
  const reduceMotion = useReducedMotion();
  return (
    <motion.div
      className="empty-state"
      initial={reduceMotion ? false : { opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: reduceMotion ? 0 : 0.24 }}
    >
      <svg className="empty-art" viewBox="0 0 160 112" role="img" aria-label="An empty ticket outline">
        <path d="M22 18h116v24a13 13 0 0 0 0 26v26H22V68a13 13 0 0 0 0-26V18Z" />
        <path d="M82 28v8m0 8v8m0 8v8m0 8v8m0 8v8" />
        <path d="M47 48h20m-20 15h18" />
        <SearchX x="94" y="46" size="25" strokeWidth="1.7" />
      </svg>
      <h2>{title}</h2>
      {detail && <p>{detail}</p>}
    </motion.div>
  );
}

export function ErrorState({ message, onRetry }) {
  return (
    <div className="error-state" role="alert">
      <p>{message}</p>
      {onRetry && <button className="button button-secondary" onClick={onRetry}>Try again</button>}
    </div>
  );
}