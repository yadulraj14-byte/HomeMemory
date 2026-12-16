/**
 * Extracts a human-readable message from Axios/DRF API error responses.
 */
export function formatApiError(error, fallback = 'Something went wrong. Please try again.') {
  const data = error?.response?.data;
  if (!data) return fallback;
  if (typeof data === 'string') return data;

  if (data.detail) return String(data.detail);
  if (data.error) return String(data.error);
  if (data.message) return String(data.message);

  if (typeof data === 'object') {
    const parts = Object.entries(data).map(([field, val]) => {
      const text = Array.isArray(val) ? val.join(' ') : String(val);
      if (field === 'non_field_errors') return text;
      const label = field.replace(/_/g, ' ');
      return `${label.charAt(0).toUpperCase() + label.slice(1)}: ${text}`;
    });
    if (parts.length > 0) return parts.join(' • ');
  }

  return fallback;
}

