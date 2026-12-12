import { describe, expect, it } from 'vitest';

const loadHelpers = () => import('./bookingRules.js');

describe('formatPrice', () => {
  it('formats decimal values and numeric strings as USD', async () => {
    const { formatPrice } = await loadHelpers();

    expect(formatPrice('10.50')).toBe('$10.50');
    expect(formatPrice(12.5)).toBe('$12.50');
  });
});

describe('formatDateTime', () => {
  it('formats a timezone-aware ISO value in the local timezone', async () => {
    const { formatDateTime } = await loadHelpers();
    const isoDate = '2025-03-08T14:30:00Z';
    const expected = new Intl.DateTimeFormat(undefined, {
      dateStyle: 'medium',
      timeStyle: 'short',
    }).format(new Date(isoDate));

    expect(formatDateTime(isoDate)).toBe(expected);
  });
});

describe('canBook', () => {
  const now = new Date('2025-03-08T14:30:00Z');

  it('rejects sold-out events', async () => {
    const { canBook } = await loadHelpers();

    expect(canBook({ seats_available: 0, starts_at: '2025-03-08T15:00:00Z' }, now)).toBe(false);
  });

  it('rejects events that start at or before now', async () => {
    const { canBook } = await loadHelpers();

    expect(canBook({ seats_available: 1, starts_at: now.toISOString() }, now)).toBe(false);
  });

  it('allows available events that start in the future', async () => {
    const { canBook } = await loadHelpers();

    expect(canBook({ seats_available: 1, starts_at: '2025-03-08T15:00:00Z' }, now)).toBe(true);
  });
});

describe('canCancel', () => {
  const now = new Date('2025-03-08T14:30:00Z');
  const futureEvent = { starts_at: '2025-03-08T15:00:00Z' };

  it('allows only confirmed bookings before the event starts', async () => {
    const { canCancel } = await loadHelpers();

    expect(canCancel({ status: 'confirmed' }, futureEvent, now)).toBe(true);
    expect(canCancel({ status: 'cancelled' }, futureEvent, now)).toBe(false);
    expect(canCancel({ status: 'confirmed' }, { starts_at: now.toISOString() }, now)).toBe(false);
  });
});

describe('parseApiError', () => {
  it('returns a readable message from a string detail', async () => {
    const { parseApiError } = await loadHelpers();

    expect(parseApiError({ detail: 'Event has already started' })).toBe('Event has already started');
  });

  it('summarizes FastAPI validation locations and messages', async () => {
    const { parseApiError } = await loadHelpers();

    expect(parseApiError({
      detail: [
        { loc: ['body', 'name'], msg: 'Field required', type: 'missing' },
        { loc: ['body', 'price'], msg: 'Input should be greater than or equal to 0', type: 'greater_than_equal' },
      ],
    })).toBe('name: Field required; price: Input should be greater than or equal to 0');
  });
});