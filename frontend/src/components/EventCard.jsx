import { motion, useReducedMotion } from 'motion/react';
import { ArrowUpRight, MapPin } from 'lucide-react';
import { canBook, formatDateTime, formatPrice } from '../lib/bookingRules.js';

const monthFormatter = new Intl.DateTimeFormat(undefined, { month: 'short' });

export function EventCard({ event, index, onBook }) {
  const reduceMotion = useReducedMotion();
  const start = new Date(event.starts_at);
  const bookable = canBook(event);
  const reason = event.seats_available <= 0
    ? 'Sold out'
    : start <= new Date()
      ? 'Event started'
      : 'Unavailable';
  const seatScale = Math.min(1, Math.max(0, Number(event.seats_available) / 100));

  return (
    <motion.article
      className="event-ticket"
      layout
      initial={reduceMotion ? false : { opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{
        duration: reduceMotion ? 0 : 0.26,
        delay: reduceMotion ? 0 : Math.min(index * 0.045, 0.24),
        layout: { duration: reduceMotion ? 0 : 0.22 },
      }}
      whileHover={reduceMotion ? undefined : { y: -3 }}
    >
      <div className="ticket-date" aria-label={formatDateTime(event.starts_at)}>
        <span className="ticket-month">{monthFormatter.format(start)}</span>
        <span className="ticket-day">{String(start.getDate()).padStart(2, '0')}</span>
        <span className="ticket-time">{new Intl.DateTimeFormat(undefined, { timeStyle: 'short' }).format(start)}</span>
      </div>
      <div className="ticket-details">
        <div className="ticket-topline">
          <span className="category-label">{event.category}</span>
          <span className="ticket-code">{event.code}</span>
        </div>
        <h2>{event.name}</h2>
        <p className="ticket-venue"><MapPin size={15} aria-hidden="true" />{event.venue}</p>
        <p className="ticket-date-full">{formatDateTime(event.starts_at)}</p>
      </div>
      <div className="ticket-meta">
        <div className="ticket-price">
          <span>From</span>
          <strong>{formatPrice(event.price)}</strong>
        </div>
        <div className="seat-meter" aria-label={`${event.seats_available} seats remaining`}>
          <span className="seat-count">{event.seats_available} <small>left</small></span>
          <div className="seat-track" aria-hidden="true">
            <motion.span
              className="seat-fill"
              initial={{ scaleX: 0 }}
              animate={{ scaleX: seatScale }}
              transition={{ duration: reduceMotion ? 0 : 0.32, ease: 'easeOut' }}
            />
          </div>
        </div>
        {bookable ? (
          <motion.button
            className="button button-primary ticket-book"
            whileTap={reduceMotion ? undefined : { scale: 0.97 }}
            onClick={() => onBook(event)}
          >
            Book <ArrowUpRight size={16} aria-hidden="true" />
          </motion.button>
        ) : (
          <button className="button button-disabled ticket-book" disabled aria-label={`Booking unavailable: ${reason}`}>
            {reason}
          </button>
        )}
      </div>
    </motion.article>
  );
}