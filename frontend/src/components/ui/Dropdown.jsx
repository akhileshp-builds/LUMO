import { useEffect, useRef, useState } from "react";
import { useClickOutside } from "../../hooks/useClickOutside";

export function Dropdown({ trigger, items = [], align = "right", className = "" }) {
  const [open, setOpen] = useState(false);
  const containerRef = useRef(null);

  useClickOutside(containerRef, () => setOpen(false));

  useEffect(() => {
    if (!open) return undefined;
    const handleKeyDown = (event) => {
      if (event.key === "Escape") {
        setOpen(false);
      }
    };
    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, [open]);

  const alignmentClass = align === "left" ? "left-0" : "right-0";

  return (
    <div ref={containerRef} className={`relative inline-block ${className}`}>
      <div onClick={() => setOpen((prev) => !prev)}>{trigger({ open })}</div>

      {open ? (
        <div
          role="menu"
          className={`absolute z-40 mt-2 min-w-[12rem] rounded-xl border border-border-subtle bg-bg-elevated p-1.5 shadow-floating ${alignmentClass}`}
        >
          {items.map((item, idx) =>
            item.divider ? (
              <div key={`divider-${idx}`} className="my-1 border-t border-border-subtle" />
            ) : (
              <button
                key={item.label}
                type="button"
                role="menuitem"
                disabled={item.disabled}
                onClick={() => {
                  setOpen(false);
                  item.onClick?.();
                }}
                className={`flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-left text-sm transition-colors disabled:opacity-50 ${
                  item.danger
                    ? "text-status-danger hover:bg-status-danger/10"
                    : "text-text-primary hover:bg-bg-secondary"
                }`}
              >
                {item.icon ? <item.icon className="h-4 w-4 shrink-0" /> : null}
                <span>{item.label}</span>
              </button>
            )
          )}
        </div>
      ) : null}
    </div>
  );
}
