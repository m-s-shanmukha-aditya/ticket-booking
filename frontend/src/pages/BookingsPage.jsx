import { useCallback, useEffect, useState } from 'react';
import { AnimatePresence, motion, useReducedMotion } from 'motion/react';
import { CalendarClock, MapPin } from 'lucide-react';
import { Dialog } from '../components/Dialog.jsx';
import { EmptyState, ErrorState, SkeletonList } from '../components/States.jsx';
import { useToast } from '../components/ToastProvider.jsx';
import { api } from '../lib/api.js';
import { canCancel, formatDateTime, formatPrice } from '../lib/bookingRules.js';

export function BookingsPage() {
  const notify = useToast();
  const reduceMotion = useReducedMotion();
  const [bookings, setBookings] = useState([]);
  const [status, setStatus] = useState('loading');
  const [error, setError] = useState('');
  const [selectedBooking, setSelectedBooking] = useState(null);
  const [cancelling, setCancelling] = useState(false);

  const loadBookings = useCallback(async () => {
    setStatus('loading');
    setError('');
    try {
      setBookings(await api('/api/bookings/me'));
      setStatus('ready');
    } catch (requestError) {
      setError(requestError.message);
      setStatus('error');
    }
  }, []);

  useEffect(() => {
    loadBookings();
  }, [loadBookings]);

  async function confirmCancellation() {
    if (!selectedBooking) return;
    setCancelling(true);
    try {
      const updated = await api(`/api/bookings/${selectedBooking.id}/cancel`, { method: 'POST' });
      setBookings((current) => current.map((booking) => (
        booking.id === updated.id ? { ...booking, status: updated.status } : booking
      )));
      notify('success', 'Booking cancelled. Seats have been returned.');
      setSelectedBooking(null);
    } catch (requestError) {
      notify('error', requestError.message);
    } finally {
      setCancelling(false);
    }
  }

  return (
    <div className="page-wrap">
      <header className="page-heading compact-heading">
        <div>
          <p className="eyebrow">YOUR ACCOUNT</p>
          <h1>My bookings.</h1>
        </div>
        <p className="page-deck">The nights you have on the calendar.</p>
      </header>

      {status === 'loading' && <SkeletonList rows={2} />}
      {status === 'error' && <ErrorState message={error} onRetry={loadBookings} />}
      {status === 'ready' && bookings.length === 0 && (
        <EmptyState title="Nothing booked yet" detail="Your confirmed tickets will be kept here." />
      )}
      {status === 'ready' && bookings.length > 0 && (
        <div className="booking-list">
          {bookings.map((booking, index) => {
            const event = booking.event;
            const cancellable = canCancel(booking, event);
            return (
              <motion.article
                className="booking-row"
                key={booking.id}
                initial={reduceMotion ? false : { opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: reduceMotion ? 0 : 0.22, delay: reduceMotion ? 0 : Math.min(index * 0.04, 0.2) }}
              >
                <div className="booking-event">
                  <span className="booking-event-code">{event.code}</span>
                  <h2>{event.name}</h2>
                  <p><MapPin size={14} aria-hidden="true" />{event.venue}</p>
                  <p><CalendarClock size={14} aria-hidden="true" />{formatDateTime(event.starts_at)}</p>
                </div>
                <div className="booking-fact">
                  <span>Tickets</span>
                  <strong>{booking.tickets}</strong>
                </div>
                <div className="booking-fact">
                  <span>Total</span>
                  <strong>{formatPrice(booking.total_price)}</strong>
                </div>
                <div className="booking-fact booking-when">
                  <span>Booked</span>
                  <strong>{formatDateTime(booking.booked_at)}</strong>
                </div>
                <div className="booking-status-cell">
                  <span className={`status-label status-${booking.status}`}>{booking.status}</span>
                  {cancellable && (
                    <button className="text-button danger-text" onClick={() => setSelectedBooking(booking)}>
                      Cancel booking
                    </button>
                  )}
                </div>
              </motion.article>
            );
          })}
        </div>
      )}

      <AnimatePresence>
        {selectedBooking && (
          <Dialog title="Cancel this booking?" onClose={() => setSelectedBooking(null)} className="confirm-dialog">
            <div className="dialog-form">
              <p className="confirm-copy">
                Cancel {selectedBooking.tickets} {selectedBooking.tickets === 1 ? 'ticket' : 'tickets'} for {selectedBooking.event.name}?
              </p>
              <div className="dialog-actions">
                <button className="button button-secondary" onClick={() => setSelectedBooking(null)} disabled={cancelling}>
                  Keep booking
                </button>
                <button className="button button-danger" onClick={confirmCancellation} disabled={cancelling}>
                  {cancelling ? 'Cancelling…' : 'Confirm cancellation'}
                </button>
              </div>
            </div>
          </Dialog>
        )}
      </AnimatePresence>
    </div>
  );
}