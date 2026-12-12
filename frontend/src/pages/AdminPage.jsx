import { useCallback, useEffect, useState } from 'react';
import { AnimatePresence, motion, useReducedMotion } from 'motion/react';
import { CalendarPlus, Pencil, Plus, Trash2 } from 'lucide-react';
import { Dialog } from '../components/Dialog.jsx';
import { EmptyState, ErrorState, SkeletonList } from '../components/States.jsx';
import { EventForm } from '../components/EventForm.jsx';
import { useToast } from '../components/ToastProvider.jsx';
import { api } from '../lib/api.js';
import { formatDateTime, formatPrice } from '../lib/bookingRules.js';

export function AdminPage() {
  const notify = useToast();
  const reduceMotion = useReducedMotion();
  const [events, setEvents] = useState([]);
  const [status, setStatus] = useState('loading');
  const [error, setError] = useState('');
  const [editingEvent, setEditingEvent] = useState(undefined);
  const [deletingEvent, setDeletingEvent] = useState(null);
  const [seatsEvent, setSeatsEvent] = useState(null);
  const [seatCount, setSeatCount] = useState(1);
  const [seatError, setSeatError] = useState('');
  const [seatValidation, setSeatValidation] = useState('');
  const [addingSeats, setAddingSeats] = useState(false);

  const loadEvents = useCallback(async () => {
    setStatus('loading');
    setError('');
    try {
      setEvents(await api('/api/events'));
      setStatus('ready');
    } catch (requestError) {
      setError(requestError.message);
      setStatus('error');
    }
  }, []);

  useEffect(() => {
    loadEvents();
  }, [loadEvents]);

  async function saveEvent(payload) {
    if (editingEvent) {
      await api(`/api/events/${editingEvent.id}`, {
        method: 'PUT',
        body: JSON.stringify(payload),
      });
      notify('success', 'Event updated.');
    } else {
      await api('/api/events', { method: 'POST', body: JSON.stringify(payload) });
      notify('success', 'Event created.');
    }
    setEditingEvent(undefined);
    await loadEvents();
  }

  async function deleteEvent() {
    try {
      await api(`/api/events/${deletingEvent.id}`, { method: 'DELETE' });
      notify('success', 'Event deleted.');
      setDeletingEvent(null);
      await loadEvents();
    } catch (requestError) {
      notify('error', requestError.message);
    }
  }

  async function addSeats(event) {
    setSeatError('');
    setSeatValidation('');
    setAddingSeats(true);
    try {
      await api(`/api/events/${event.id}/add-seats`, {
        method: 'POST',
        body: JSON.stringify({ seats: Number(seatCount) }),
      });
      setSeatsEvent(null);
      notify('success', `${seatCount} ${Number(seatCount) === 1 ? 'seat' : 'seats'} added.`);
      await loadEvents();
    } catch (requestError) {
      setSeatError(requestError.message);
      const details = requestError.body?.detail;
      if (Array.isArray(details)) {
        setSeatValidation(details.find((item) => item.loc?.includes('seats'))?.msg || 'Invalid seat count');
      }
      if (requestError.status === 409) notify('error', requestError.message);
    } finally {
      setAddingSeats(false);
    }
  }

  return (
    <div className="page-wrap">
      <header className="page-heading compact-heading admin-heading">
        <div>
          <p className="eyebrow">OPERATIONS</p>
          <h1>Event desk.</h1>
        </div>
        <button className="button button-primary" onClick={() => setEditingEvent(null)}>
          <CalendarPlus size={17} aria-hidden="true" /> Create event
        </button>
      </header>

      {status === 'loading' && <SkeletonList rows={3} />}
      {status === 'error' && <ErrorState message={error} onRetry={loadEvents} />}
      {status === 'ready' && events.length === 0 && (
        <EmptyState title="No upcoming events" detail="Create an event to add it to the calendar." />
      )}
      {status === 'ready' && events.length > 0 && (
        <div className="admin-table" role="table" aria-label="Upcoming events">
          <div className="admin-table-head" role="row">
            <span role="columnheader">Event</span>
            <span role="columnheader">Date</span>
            <span role="columnheader">Price</span>
            <span role="columnheader">Seats</span>
            <span role="columnheader">Actions</span>
          </div>
          {events.map((event, index) => (
            <motion.div
              className="admin-event-row"
              key={event.id}
              role="row"
              initial={reduceMotion ? false : { opacity: 0, y: 7 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: reduceMotion ? 0 : 0.2, delay: reduceMotion ? 0 : Math.min(index * 0.035, 0.18) }}
            >
              <div className="admin-event-name" role="cell">
                <strong>{event.name}</strong>
                <span>{event.code} · {event.venue}</span>
              </div>
              <span role="cell">{formatDateTime(event.starts_at)}</span>
              <span role="cell">{formatPrice(event.price)}</span>
              <span className="admin-seat-count" role="cell">{event.seats_available}</span>
              <div className="admin-actions" role="cell">
                <button className="icon-button" onClick={() => setSeatsEvent(event)} aria-label={`Add seats to ${event.name}`} title="Add seats">
                  <Plus size={17} aria-hidden="true" />
                </button>
                <button className="icon-button" onClick={() => setEditingEvent(event)} aria-label={`Edit ${event.name}`} title="Edit event">
                  <Pencil size={16} aria-hidden="true" />
                </button>
                <button className="icon-button danger-icon" onClick={() => setDeletingEvent(event)} aria-label={`Delete ${event.name}`} title="Delete event">
                  <Trash2 size={16} aria-hidden="true" />
                </button>
              </div>
            </motion.div>
          ))}
        </div>
      )}

      <AnimatePresence>
        {editingEvent !== undefined && (
          <Dialog
            title={editingEvent ? 'Edit event' : 'Create event'}
            onClose={() => setEditingEvent(undefined)}
            className="admin-dialog"
          >
            <EventForm
              event={editingEvent}
              onSave={saveEvent}
              onCancel={() => setEditingEvent(undefined)}
            />
          </Dialog>
        )}
        {deletingEvent && (
          <Dialog title="Delete event?" onClose={() => setDeletingEvent(null)} className="confirm-dialog">
            <div className="dialog-form">
              <p className="confirm-copy">Delete <strong>{deletingEvent.name}</strong>? Events with bookings cannot be deleted.</p>
              <div className="dialog-actions">
                <button className="button button-secondary" onClick={() => setDeletingEvent(null)}>Keep event</button>
                <button className="button button-danger" onClick={deleteEvent}>Delete event</button>
              </div>
            </div>
          </Dialog>
        )}
        {seatsEvent && (
          <Dialog title="Add seats" onClose={() => setSeatsEvent(null)} className="confirm-dialog">
            <form className="dialog-form" onSubmit={(event) => { event.preventDefault(); addSeats(seatsEvent); }}>
              <p className="confirm-copy">Add seats to <strong>{seatsEvent.name}</strong>.</p>
              <label className="field">
                <span>Seats to add</span>
                <input type="number" min="1" step="1" required value={seatCount} onChange={(event) => setSeatCount(event.target.value)} />
                {seatValidation && <small className="field-error">{seatValidation}</small>}
              </label>
              {seatError && <p className="form-error" role="alert">{seatError}</p>}
              <div className="dialog-actions">
                <button type="button" className="button button-secondary" onClick={() => setSeatsEvent(null)} disabled={addingSeats}>Cancel</button>
                <button className="button button-primary" disabled={addingSeats}>{addingSeats ? 'Adding…' : 'Add seats'}</button>
              </div>
            </form>
          </Dialog>
        )}
      </AnimatePresence>
    </div>
  );
}