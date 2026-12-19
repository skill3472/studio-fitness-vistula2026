import { useEffect, useRef } from "react";

export default function Modal({ open, onClose, title, children, labelledBy = "modal-title" }) {
  const ref = useRef(null);

  useEffect(() => {
    const dialog = ref.current;
    if (!dialog) return;
    if (open && !dialog.open) dialog.showModal();
    if (!open && dialog.open) dialog.close();
  }, [open]);

  return (
    <dialog
      ref={ref}
      className="modal"
      aria-labelledby={labelledBy}
      onClose={onClose}
      onClick={event => event.target === ref.current && onClose()}
    >
      {open && (
        <div className="modal-body">
          <div className="modal-head">
            <h2 id={labelledBy}>{title}</h2>
            <button className="modal-close" type="button" onClick={onClose} aria-label="Zamknij">
              ×
            </button>
          </div>
          {children}
        </div>
      )}
    </dialog>
  );
}
