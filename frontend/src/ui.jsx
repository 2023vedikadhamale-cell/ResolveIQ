import { useEffect, useState, useRef } from "react";
import { api, human, fmt } from "./api";
import { X, ChevronLeft, ChevronRight } from "lucide-react";

export function useData(paths, revision = 0) {
  const key = JSON.stringify([paths, revision]);
  const [state, set] = useState({});
  useEffect(() => {
    const controller = new AbortController();
    const [urls] = JSON.parse(key);
    Promise.all([urls].flat().map((p) => api(p, { signal: controller.signal })))
      .then((results) => {
        if (!controller.signal.aborted)
          set({ key, data: Array.isArray(urls) ? results : results[0] });
      })
      .catch((e) => {
        if (!controller.signal.aborted) set({ key, error: e.message });
      });
    return () => controller.abort();
  }, [key]);
  return state.key === key ? state : {};
}
export function Wait({ error }) {
  return error ? (
    <p role="alert">
      {error} <button onClick={() => location.reload()}>Retry</button>
    </p>
  ) : (
    <p role="status">Loading…</p>
  );
}
export function Card({ title, action, children, wide = false }) {
  return (
    <section className={"card " + (wide ? "wide" : "")}>
      {title && (
        <div className="row">
          <h2>{title}</h2>
          {action}
        </div>
      )}
      {children}
    </section>
  );
}
export function Panel({ title, close, children }) {
  const ref = useRef();
  useEffect(() => {
    const el = ref.current;
    el.showModal();
    return () => el.close();
  }, []);
  return (
    <dialog ref={ref} onCancel={close} aria-label={title}>
      <div className="row">
        <h2>{title}</h2>
        <button aria-label="Close" onClick={close}>
          <X size={17} />
        </button>
      </div>
      {children}
    </dialog>
  );
}
export function Pager({ result, setPage }) {
  const { page, page_size, total } = result;
  return (
    <div className="row mt-4">
      <small>{fmt(total)} records</small>
      <div className="flex items-center gap-2">
        <button
          aria-label="Previous page"
          disabled={page <= 1}
          onClick={() => setPage(page - 1)}
        >
          <ChevronLeft size={16} />
        </button>
        {page} / {Math.max(1, Math.ceil(total / page_size))}
        <button
          aria-label="Next page"
          disabled={page * page_size >= total}
          onClick={() => setPage(page + 1)}
        >
          <ChevronRight size={16} />
        </button>
      </div>
    </div>
  );
}
export function Table({ headers, rows }) {
  return rows.length ? (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            {headers.map((h) => (
              <th key={h}>{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i}>
              {r.map((v, j) => (
                <td key={j}>{v ?? "—"}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  ) : (
    <p>No matching records.</p>
  );
}
export function Facts({ data }) {
  return (
    <dl>
      {Object.entries(data)
        .filter(([, v]) => v == null || typeof v !== "object")
        .map(([k, v]) => (
          <div key={k}>
            <dt>{human(k)}</dt>
            <dd>
              {typeof v === "number"
                ? Number.isInteger(v)
                  ? fmt(v)
                  : v.toPrecision(5)
                : String(v ?? "—")}
            </dd>
          </div>
        ))}
    </dl>
  );
}
export function Select({ label, options, blank, ...props }) {
  return (
    <label>
      {label}
      <select {...props}>
        {blank && <option value="">{blank}</option>}
        {options.map((x) => (
          <option key={x}>{x}</option>
        ))}
      </select>
    </label>
  );
}
