import { useEffect } from 'react';
import './FeedbackUI.css';

function ToastIcon({ type }) {
  if (type === 'success') {
    return (
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
        <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" />
        <polyline points="22 4 12 14.01 9 11.01" />
      </svg>
    );
  }
  if (type === 'reject' || type === 'error') {
    return (
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round">
        <circle cx="12" cy="12" r="10" />
        <line x1="15" y1="9" x2="9" y2="15" />
        <line x1="9" y1="9" x2="15" y2="15" />
      </svg>
    );
  }
  if (type === 'warning') {
    return (
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.3" strokeLinecap="round" strokeLinejoin="round">
        <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z" />
        <line x1="12" y1="9" x2="12" y2="13" />
        <line x1="12" y1="17" x2="12.01" y2="17" />
      </svg>
    );
  }
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.3" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="12" cy="12" r="10" />
      <line x1="12" y1="16" x2="12" y2="12" />
      <line x1="12" y1="8" x2="12.01" y2="8" />
    </svg>
  );
}

const DEFAULT_TITLES = {
  success: 'Success',
  reject: 'Rejected',
  error: 'Action Failed',
  warning: 'Notice',
  info: 'Update',
};

const TAG_LABELS = {
  success: 'Success',
  reject: 'Rejected',
  error: 'Error',
  warning: 'Warning',
  info: 'Info',
};

export function ToastContainer({ toasts, onDismiss }) {
  if (!toasts || toasts.length === 0) return null;

  return (
    <div className="hm-toast-stack" aria-live="polite" aria-atomic="false">
      {toasts.map((toast) => {
        const type = toast.type || 'info';
        const duration = toast.duration || 4200;
        const isAlert = type === 'error' || type === 'reject';

        return (
          <div
            key={toast.id}
            className={`hm-toast hm-toast--${type}`}
            role={isAlert ? 'alert' : 'status'}
          >
            <div className="hm-toast-icon" aria-hidden="true">
              <ToastIcon type={type} />
            </div>

            <div className="hm-toast-body">
              <div className="hm-toast-header">
                <h4 className="hm-toast-title">
                  {toast.title || DEFAULT_TITLES[type] || 'Notification'}
                </h4>
                <span className="hm-toast-tag">
                  {toast.tag || TAG_LABELS[type] || 'Info'}
                </span>
              </div>
              {toast.message && <p className="hm-toast-message">{toast.message}</p>}
            </div>

            <button
              type="button"
              className="hm-toast-close"
              onClick={() => onDismiss(toast.id)}
              aria-label="Dismiss notification"
            >
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round">
                <line x1="18" y1="6" x2="6" y2="18" />
                <line x1="6" y1="6" x2="18" y2="18" />
              </svg>
            </button>

            <div
              className="hm-toast-progress"
              style={{ animationDuration: `${duration}ms` }}
            />
          </div>
        );
      })}
    </div>
  );
}

export function ConfirmDialog({ dialog, onCancel, onConfirm, isProcessing }) {
  useEffect(() => {
    if (!dialog) return undefined;
    const handleKeyDown = (event) => {
      if (event.key === 'Escape' && !isProcessing) {
        onCancel();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [dialog, isProcessing, onCancel]);

  if (!dialog) return null;

  const tone = dialog.tone || 'danger';

  return (
    <div
      className="hm-confirm-backdrop"
      onClick={() => {
        if (!isProcessing) onCancel();
      }}
      role="dialog"
      aria-modal="true"
      aria-labelledby="hm-confirm-title"
      aria-describedby="hm-confirm-desc"
    >
      <div className="hm-confirm-card" onClick={(e) => e.stopPropagation()}>
        <div className={`hm-confirm-icon-wrap hm-confirm-icon-wrap--${tone}`} aria-hidden="true">
          {tone === 'success' ? (
            <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.3" strokeLinecap="round" strokeLinejoin="round">
              <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" />
              <polyline points="22 4 12 14.01 9 11.01" />
            </svg>
          ) : tone === 'warning' ? (
            <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z" />
              <line x1="12" y1="9" x2="12" y2="13" />
              <line x1="12" y1="17" x2="12.01" y2="17" />
            </svg>
          ) : (
            <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
              <circle cx="12" cy="12" r="10" />
              <line x1="15" y1="9" x2="9" y2="15" />
              <line x1="9" y1="9" x2="15" y2="15" />
            </svg>
          )}
        </div>

        <h3 id="hm-confirm-title" className="hm-confirm-title">
          {dialog.title}
        </h3>
        <p id="hm-confirm-desc" className="hm-confirm-message">
          {dialog.message}
        </p>

        <div className="hm-confirm-actions">
          <button
            type="button"
            className="hm-confirm-cancel"
            onClick={onCancel}
            disabled={isProcessing}
          >
            {dialog.cancelText || 'Cancel'}
          </button>
          <button
            type="button"
            className={`hm-confirm-submit hm-confirm-submit--${tone}`}
            onClick={onConfirm}
            disabled={isProcessing}
          >
            {isProcessing ? 'Please wait...' : dialog.confirmText || 'Confirm'}
          </button>
        </div>
      </div>
    </div>
  );
}
