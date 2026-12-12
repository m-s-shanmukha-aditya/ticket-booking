const currencyFormatter = new Intl.NumberFormat('en-US', {
  style: 'currency',
  currency: 'USD',
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

const localDateTimeFormatter = new Intl.DateTimeFormat(undefined, {
  dateStyle: 'medium',
  timeStyle: 'short',
});

function asDate(value) {
  return value instanceof Date ? value : new Date(value);
}

export function formatPrice(price) {
  const amount = Number(price);
  return Number.isFinite(amount) ? currencyFormatter.format(amount) : '—';
}

export function formatDateTime(value) {
  const date = asDate(value);
  return Number.isNaN(date.getTime()) ? '—' : localDateTimeFormatter.format(date);
}

export function canBook(event, now = new Date()) {
  if (!event || Number(event.seats_available) <= 0) return false;
  const startsAt = asDate(event.starts_at);
  return !Number.isNaN(startsAt.getTime()) && startsAt > asDate(now);
}

export function canCancel(booking, event, now = new Date()) {
  if (booking?.status !== 'confirmed' || !event?.starts_at) return false;
  const startsAt = asDate(event.starts_at);
  return !Number.isNaN(startsAt.getTime()) && startsAt > asDate(now);
}

export function parseApiError(body) {
  if (typeof body?.detail === 'string' && body.detail.trim()) {
    return body.detail.trim();
  }

  if (Array.isArray(body?.detail)) {
    const messages = body.detail
      .map((item) => {
        if (typeof item === 'string') return item;
        const path = Array.isArray(item?.loc)
          ? item.loc.filter((part) => !['body', 'query', 'path'].includes(part)).join('.')
          : '';
        const message = item?.msg || item?.message;
        if (!message) return '';
        return path ? `${path}: ${message}` : message;
      })
      .filter(Boolean);

    if (messages.length) return [...new Set(messages)].join('; ');
  }

  return 'Something went wrong. Please try again.';
}