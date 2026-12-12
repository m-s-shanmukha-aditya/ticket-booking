import { useEffect, useState } from 'react';
import { AnimatePresence, motion, useReducedMotion } from 'motion/react';
import { Filter, RotateCcw, Search } from 'lucide-react';
import { Dialog } from '../components/Dialog.jsx';
import { EmptyState, ErrorState, SkeletonList } from '../components/States.jsx';
import { EventCard } from '../components/EventCard.jsx';
import { useToast } from '../components/ToastProvider.jsx';
import { api } from '../lib/api.js';
import { formatPrice } from '../lib/bookingRules.js';

const emptyFilters = {
  name: '',
  venue: '',
  category: '',
  date_from: '',
  date_to: '',
  price_min: '',
  price_max: '',
};

function buildSearchParams(filters) {
  const params = new URLSearchParams();
  Object.entries(filters).forEach(([key, value]) => {
    if (!value) return;
    if (key === 'date_from') {
      params.set(key, new Date(`${value}T00:00:00`).toISOString());
    } else if (key === 'date_to') {
      params.set(key, new Date(`${value}T23:59:59.999`).toISOString());
    } else {
      params.set(key, value);
    }
  });
  return params.toString();
}

export function EventsPage() {
  const notify = useToast();
  const reduceMotion = useReducedMotion();
  const [filters, setFilters] = useState(emptyFilters);
  const [events, setEvents] = useState([]);
  const [status, setStatus] = useState('loading');
  const [error, setError] = useState('');
  const [selectedEvent, setSelectedEvent] = useState(null);
  const [tickets, setTickets] = useState(1);
  const [booking, setBooking] = useState(false);
  const [bookingError, setBookingError] = useState('');

  async function searchEvents(values = filters) {
    setStatus('loading');
    setError('');
    try {
      const query = buildSearchParams(values);
      const result = await api(`/api/events/search${query ? `?${query}` : ''}`);
      setEvents(result);
      setStatus('ready');
    } catch (requestError) {
      setError(requestError.message);
      setStatus('error');
    }
  }

  useEffect(() => {
    searchEvents(emptyFilters);
  }, []);

  function updateFilter(event) {
    setFilters((current) => ({ ...current, [event.target.name]: event.target.value }));
  }

  function clearFilters() {
    setFilters(emptyFilters);
    searchEvents(emptyFilters);
  }

  async function submitBooking(event) {
    event.preventDefault();
    if (!selectedEvent) return;
    setBooking(true);
    setBookingError('');
    try {
      await api(`/api/events/${selectedEvent.id}/book`, {
        method: 'POST',
        body: JSON.stringify({ tickets: Number(tickets) }),
      });
      notify('success', `${tickets} ${Number(tickets) === 1 ? 'ticket' : 'tickets'} booked for ${selectedEvent.name}.`);
      setSelectedEvent(null);
      await searchEvents();
    } catch (requestError) {
      setBookingError(requestError.message);
      if (requestError.status === 409) notify('error', requestError.message);
    } finally {
      setBooking(false);
    }
  }

  return (
    <div className="page-wrap">
      <header className="page-heading">
        <div>
          <p className="eyebrow">THE CALENDAR</p>
          <h1>Find your next<br className="heading-break" /> night out.</h1>
        </div>
        <p className="page-deck">A good plan starts with a date.</p>
      </header>

      <form className="filter-panel" onSubmit={(event) => { event.preventDefault(); searchEvents(); }}>
        <div className="filter-heading">
          <span><Filter size={16} aria-hidden="true" /> Find an event</span>
          <button type="button" className="text-button" onClick={clearFilters}>
            <RotateCcw size={14} aria-hidden="true" /> Clear filters
          </button>
        </div>
        <div className="filter-grid">
          <label className="field filter-wide">
            <span>Event name</span>
            <input name="name" value={filters.name} onChange={updateFilter} placeholder="Search names" />
          </label>
          <label className="field filter-wide">
            <span>Venue</span>
            <input name="venue" value={filters.venue} onChange={updateFilter} placeholder="Search venues" />
          </label>
          <label className="field">
            <span>Category</span>
            <select name="category" value={filters.category} onChange={updateFilter}>
              <option value="">All categories</option>
              <option value="concert">Concert</option>
              <option value="conference">Conference</option>
              <option value="sports">Sports</option>
              <option value="theatre">Theatre</option>
            </select>
          </label>
          <label className="field">
            <span>From</span>
            <input type="date" name="date_from" value={filters.date_from} onChange={updateFilter} />
          </label>
          <label className="field">
            <span>To</span>
            <input type="date" name="date_to" value={filters.date_to} onChange={updateFilter} />
          </label>
          <label className="field">
            <span>Min price</span>
            <input type="number" min="0" step="0.01" name="price_min" value={filters.price_min} onChange={updateFilter} placeholder="$0" />
          </label>
          <label className="field">
            <span>Max price</span>
            <input type="number" min="0" step="0.01" name="price_max" value={filters.price_max} onChange={updateFilter} placeholder="No limit" />
          </label>
          <button className="button button-primary filter-submit" type="submit">
            <Search size={16} aria-hidden="true" /> Search
          </button>
        </div>
      </form>

      <div className="results-heading">
        <h2>Upcoming events</h2>
        {status === 'ready' && <span>{events.length} {events.length === 1 ? 'event' : 'events'}</span>}
      </div>

      {status === 'loading' && <SkeletonList />}
      {status === 'error' && <ErrorState message={error} onRetry={() => searchEvents()} />}
      {status === 'ready' && events.length === 0 && (
        <EmptyState title="No events found" detail="Try a different search or clear the filters." />
      )}
      {status === 'ready' && events.length > 0 && (
        <motion.div className="event-list" layout transition={{ duration: reduceMotion ? 0 : 0.22 }}>
          <AnimatePresence mode="popLayout">
            {events.map((event, index) => (
              <EventCard key={event.id} event={event} index={index} onBook={(item) => {
                setSelectedEvent(item);
                setTickets(1);
                setBookingError('');
              }} />
            ))}
          </AnimatePresence>
        </motion.div>
      )}

      <AnimatePresence>
        {selectedEvent && (
          <Dialog title="Book tickets" onClose={() => setSelectedEvent(null)} className="booking-dialog">
            <form className="dialog-form" onSubmit={submitBooking}>
              <div className="dialog-event-summary">
                <span className="category-label">{selectedEvent.category}</span>
                <strong>{selectedEvent.name}</strong>
                <span>{selectedEvent.venue}</span>
              </div>
              <label className="field ticket-quantity">
                <span>Number of tickets</span>
                <input
                  type="number"
                  min="1"
                  max={selectedEvent.seats_available}
                  step="1"
                  value={tickets}
                  onChange={(event) => {
                    const count = Number(event.target.value);
                    setTickets(Math.max(1, Math.min(selectedEvent.seats_available, count || 1)));
                  }}
                  required
                  autoFocus
                />
              </label>
              <div className="dialog-total">
                <span>Total</span>
                <AnimatePresence mode="wait" initial={false}>
                  <motion.strong
                    key={`${selectedEvent.price}-${tickets}`}
                    initial={reduceMotion ? false : { opacity: 0, y: 5 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={reduceMotion ? undefined : { opacity: 0, y: -4 }}
                    transition={{ duration: reduceMotion ? 0 : 0.16 }}
                    aria-live="polite"
                  >
                    {formatPrice(Number(selectedEvent.price) * Number(tickets))}
                  </motion.strong>
                </AnimatePresence>
              </div>
              {bookingError && <p className="form-error" role="alert">{bookingError}</p>}
              <button className="button button-primary dialog-submit" disabled={booking}>
                {booking ? 'Booking…' : 'Confirm booking'}
              </button>
            </form>
          </Dialog>
        )}
      </AnimatePresence>
    </div>
  );
}