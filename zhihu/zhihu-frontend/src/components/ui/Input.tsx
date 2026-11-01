import type { InputHTMLAttributes, ReactNode } from "react";

export const inputClass = "h-9 w-full rounded-[8px] border border-[var(--color-border-strong)] bg-white px-3 text-sm text-[var(--color-text)] placeholder:text-[var(--color-text-muted)] focus:border-[var(--color-primary)] focus:outline-none";

export function Input({ label, hint, className = "", ...props }: InputHTMLAttributes<HTMLInputElement> & { label?: ReactNode; hint?: ReactNode }) {
  const field = <input {...props} className={`${inputClass} ${className}`} />;
  if (!label) return field;
  return (
    <label className="block">
      <span className="mb-1.5 block text-[13px] font-medium text-[var(--color-text-secondary)]">{label}</span>
      {field}
      {hint && <span className="mt-1 block text-xs text-[var(--color-text-muted)]">{hint}</span>}
    </label>
  );
}
