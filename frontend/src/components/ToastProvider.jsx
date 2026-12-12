import { createContext, useContext, useEffect, useState } from 'react';
import { AnimatePresence, motion, useReducedMotion } from 'motion/react';
import { CircleCheck, CircleX, X } from 'lucide-react';

const ToastContext = createContext(null);

function Toast({ toast, dismiss }) {
  const reduceMotion = useReducedMotion();
  const Icon = toast.type === 'error' ? CircleX : CircleCheck;

  useEffect(() => {
    const timer = window.setTimeout(() => dismiss(toast.id), 4200);
    return () => window.clearTimeout(timer);
  }, [dismiss, toast.id]);

  return (
    <motion.li
      initial={reduceMotion ? false : { opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      exit={reduceMotion ? undefined : { opacity: 0, y: 8 }}
      transition={{ duration: reduceMotion ? 0 : 0.22, ease: 'easeOut' }}
      className={`toast toast-${toast.type}`}
      role={toast.type === 'error' ? 'alert' : 'status'}
    >
      <Icon aria-hidden="true" size={18} />
      <span>{toast.message}</span>
      <button className="icon-button toast-close" onClick={() => dismiss(toast.id)} aria-label="Dismiss message">
        <X size={16} aria-hidden="true" />
      </button>
    </motion.li>
  );
}

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([]);

  function dismiss(id) {
    setToasts((current) => current.filter((toast) => toast.id !== id));
  }

  function notify(type, message) {
    setToasts((current) => [...current, { id: crypto.randomUUID(), type, message }]);
  }

  return (
    <ToastContext.Provider value={notify}>
      {children}
      <ol className="toast-stack" aria-live="polite" aria-relevant="additions removals">
        <AnimatePresence initial={false}>
          {toasts.map((toast) => <Toast key={toast.id} toast={toast} dismiss={dismiss} />)}
        </AnimatePresence>
      </ol>
    </ToastContext.Provider>
  );
}

export function useToast() {
  const notify = useContext(ToastContext);
  if (!notify) throw new Error('useToast must be used within ToastProvider');
  return notify;
}