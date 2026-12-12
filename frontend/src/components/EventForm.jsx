import { useState } from 'react';
import { getValidationErrors } from '../lib/api.js';

const categories = ['concert', 'conference', 'sports', 'theatre'];

function toLocalInput(value) {
  if (!value) return '';
  const date = new Date(value);
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
}

export function EventForm({ event, onSave, onCancel }) {
  const [values, setValues] = useState({
    code: event?.code || '',
    name: event?.name || '',
    venue: event?.venue || '',
    category: event?.category || 'concert',
    starts_at: toLocalInput(event?.starts_at),
    price: event?.price ?? '',
    seats_available: event?.seats_available ?? 0,
  });
  const [fieldErrors, setFieldErrors] = useState({});
  const [formError, setFormError] = useState('');
  const [saving, setSaving] = useState(false);

  async function submit(eventObject) {
    eventObject.preventDefault();
    setFieldErrors({});
    setFormError('');
    setSaving(true);
    const payload = {
      code: values.code,
      name: values.name,
      venue: values.venue,
      category: values.category,
      starts_at: new Date(values.starts_at).toISOString(),
      price: values.price,
    };
    if (!event) payload.seats_available = Number(values.seats_available);

    try {
      await onSave(payload);
    } catch (error) {
      setFieldErrors(getValidationErrors(error));
      setFormError(error.message);
    } finally {
      setSaving(false);
    }
  }

  function field(name, label, input, hint) {
    return (
      <label className="field" key={name}>
        <span>{label}</span>
        {input}
        {hint && <small className="field-error">{hint}</small>}
        {fieldErrors[name] && <small className="field-error">{fieldErrors[name]}</small>}
      </label>
    );
  }

  return (
    <form className="event-form" onSubmit={submit}>
      <div className="form-grid-two">
        {field('code', 'Event code', (
          <input required maxLength="64" value={values.code} onChange={(event) => setValues({ ...values, code: event.target.value })} />
        ))}
        {field('category', 'Category', (
          <select value={values.category} onChange={(event) => setValues({ ...values, category: event.target.value })}>
            {categories.map((category) => <option value={category} key={category}>{category}</option>)}
          </select>
        ))}
      </div>
      {field('name', 'Event name', (
        <input required maxLength="255" value={values.name} onChange={(event) => setValues({ ...values, name: event.target.value })} />
      ))}
      {field('venue', 'Venue', (
        <input required maxLength="255" value={values.venue} onChange={(event) => setValues({ ...values, venue: event.target.value })} />
      ))}
      <div className="form-grid-two">
        {field('starts_at', 'Starts at', (
          <input type="datetime-local" required value={values.starts_at} onChange={(event) => setValues({ ...values, starts_at: event.target.value })} />
        ))}
        {field('price', 'Price per ticket', (
          <input type="number" min="0" step="0.01" required value={values.price} onChange={(event) => setValues({ ...values, price: event.target.value })} />
        ))}
      </div>
      {!event && field('seats_available', 'Starting seats', (
        <input type="number" min="0" step="1" required value={values.seats_available} onChange={(event) => setValues({ ...values, seats_available: event.target.value })} />
      ))}
      {formError && <p className="form-error" role="alert">{formError}</p>}
      <div className="dialog-actions">
        <button type="button" className="button button-secondary" onClick={onCancel} disabled={saving}>Cancel</button>
        <button className="button button-primary" disabled={saving}>{saving ? 'Saving…' : event ? 'Save changes' : 'Create event'}</button>
      </div>
    </form>
  );
}