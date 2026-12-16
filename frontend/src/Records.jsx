import { useState } from "react";
import { Card, Panel, Wait, Pager, Facts, Table, Select, useData } from "./ui";
import { send, transitions, needsNote, fmt } from "./api";
import { Plus } from "lucide-react";

function History({ id }) {
  const [page, setPage] = useState(1);
  const { data, error } = useData([
    "/incidents/" + id,
    "/incidents/" + id + "/events?page=" + page,
  ]);
  if (!data) return <Wait error={error} />;
  const [item, events] = data;
  return (
    <>
      <p>
        {item.opening_category} · {item.opening_group} · {item.opening_priority}
      </p>
      <details>
        <summary>Incident fields</summary>
        <Facts data={item} />
      </details>
      <h3>Event timeline</h3>
      {events.items.map((e) => (
        <article key={e.source_row}>
          <b>
            {e.incident_state || "Unknown"} ·{" "}
            {e.assignment_group || "Unassigned"}
          </b>
          <small>
            {e.sys_updated_at} · {e.assigned_to || "No engineer"}
          </small>
        </article>
      ))}
      <Pager result={events} setPage={setPage} />
    </>
  );
}
export function Incidents() {
  const [query, setQuery] = useState("");
  const [page, setPage] = useState(1);
  const [id, open] = useState(null);
  const filters = useData(["/analytics/priorities", "/analytics/categories"]);
  const { data, error } = useData(
    "/incidents?page=" + page + "&page_size=15&" + query,
  );
  function apply(e) {
    e.preventDefault();
    setPage(1);
    setQuery(
      new URLSearchParams(
        [...new FormData(e.target)].filter(([, v]) => v),
      ).toString(),
    );
  }
  return (
    <>
      <p>Read-only · UCI historical incident log</p>
      <Card>
        <form onSubmit={apply} className="filters">
          <label>
            Incident number
            <input name="search" placeholder="Search by ID" />
          </label>
          <Select
            name="priority"
            label="Priority"
            blank="All priorities"
            options={
              filters.data?.[0].items.map((r) => r.opening_priority) || []
            }
          />
          <Select
            name="category"
            label="Category"
            blank="All categories"
            options={
              filters.data?.[1].items.map((r) => r.opening_category) || []
            }
          />
          <label>
            From
            <input type="date" name="date_from" />
          </label>
          <label>
            Through
            <input type="date" name="date_to" />
          </label>
          <Select
            name="sort"
            label="Sort by"
            options={[
              "opened_at",
              "number",
              "initial_priority",
              "final_resolution_hours",
            ]}
          />
          <Select name="direction" label="Order" options={["desc", "asc"]} />
          <button className="primary">Apply filters</button>
          <button
            type="reset"
            onClick={() => {
              setQuery("");
              setPage(1);
            }}
          >
            Reset
          </button>
        </form>
        {filters.error && <Wait error={filters.error} />}
      </Card>
      <Card>
        {data ? (
          <>
            <Table
              headers={[
                "Incident",
                "Opened",
                "Priority",
                "Category",
                "Opening group",
                "Hours",
              ]}
              rows={data.items.map((r) => [
                <button className="link" onClick={() => open(r.number)}>
                  {r.number}
                </button>,
                r.opened_at,
                r.opening_priority,
                r.opening_category,
                r.opening_group,
                fmt(r.final_resolution_hours),
              ])}
            />
            <Pager result={data} setPage={setPage} />
          </>
        ) : (
          <Wait error={error} />
        )}
      </Card>
      {id && (
        <Panel title={id} close={() => open(null)}>
          <History id={id} />
        </Panel>
      )}
    </>
  );
}
const priorities = ["Low", "Medium", "High", "Critical"];
function TicketForm({ ticket, done }) {
  const [status, setStatus] = useState(ticket?.status);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [confirm, setConfirm] = useState(false);
  const locked = ticket?.status === "Closed";
  async function save(event, archive = false) {
    event.preventDefault();
    setBusy(true);
    try {
      const body = archive
        ? undefined
        : Object.fromEntries(
            [...new FormData(event.target)].filter(([, v]) => v),
          );
      await send(
        ticket ? "/tickets/" + ticket.ticket_id : "/tickets",
        body,
        archive ? "DELETE" : ticket ? "PATCH" : "POST",
      );
      done();
    } catch (e) {
      setError(e.message);
      setBusy(false);
    }
  }
  return (
    <>
      {ticket && (
        <>
          <small>{ticket.ticket_id}</small>
          <p>
            Created {new Date(ticket.created_at).toLocaleString()} · Updated{" "}
            {new Date(ticket.updated_at).toLocaleString()}
          </p>
        </>
      )}
      <form onSubmit={save}>
        <fieldset disabled={locked || busy} className="fields">
          <label>
            Title
            <input
              name="title"
              required
              maxLength={200}
              defaultValue={ticket?.title}
            />
          </label>
          <label>
            Description
            <textarea
              name="description"
              required
              maxLength={10000}
              defaultValue={ticket?.description}
            />
          </label>
          <label>
            Category
            <input
              name="category"
              required
              maxLength={100}
              defaultValue={ticket?.category || "General"}
            />
          </label>
          <Select
            label="Priority"
            name="priority"
            options={priorities}
            defaultValue={ticket?.priority || "Medium"}
          />
          <label>
            Employee ID
            <input
              name="employee_id"
              disabled={!!ticket}
              required
              defaultValue={ticket?.employee_id || "DEMO-EMP-001"}
            />
          </label>
          {ticket && (
            <>
              <Select
                label="Status"
                name="status"
                options={[ticket.status, ...transitions[ticket.status]]}
                value={status}
                onChange={(e) => setStatus(e.target.value)}
              />
              {status !== "Open" && (
                <label>
                  Engineer ID
                  <input
                    name="engineer_id"
                    defaultValue={ticket.engineer_id || ""}
                    placeholder="Automatic assignment"
                  />
                </label>
              )}
              {needsNote(ticket.status, status) && (
                <label>
                  {status === "Resolved"
                    ? "Resolution summary"
                    : "Reopen reason"}
                  <textarea name="note" required />
                </label>
              )}
            </>
          )}
          {!locked && (
            <button className="primary">
              {ticket ? "Save changes" : "Create ticket"}
            </button>
          )}
        </fieldset>
      </form>
      {error && <p role="alert">{error}</p>}
      {ticket && (
        <>
          <h3>Activity history</h3>
          {ticket.activity.map((a, i) => (
            <article key={i}>
              <b>
                {a.action} ·{" "}
                {a.detail.changes?.status ||
                  a.detail.status ||
                  "Details changed"}
              </b>
              <small>{new Date(a.at).toLocaleString()}</small>
              {a.detail.note}
            </article>
          ))}
          {confirm ? (
            <div className="row">
              Archive this ticket?
              <button disabled={busy} onClick={(e) => save(e, true)}>
                Confirm archive
              </button>
              <button onClick={() => setConfirm(false)}>Cancel</button>
            </div>
          ) : (
            <button className="danger" onClick={() => setConfirm(true)}>
              Archive ticket
            </button>
          )}
        </>
      )}
    </>
  );
}
function Edit({ id, done }) {
  const { data, error } = useData("/tickets/" + id);
  return data ? (
    <TicketForm ticket={data} done={done} />
  ) : (
    <Wait error={error} />
  );
}
export function Tickets() {
  const [page, setPage] = useState(1);
  const [rev, refresh] = useState(0);
  const [id, open] = useState(null);
  const [search, find] = useState("");
  const [status, filter] = useState("");
  const { data, error } = useData("/tickets?page=" + page, rev);
  function done() {
    open(null);
    refresh(rev + 1);
    setPage(1);
    find("");
    filter("");
  }
  const items = data?.items.filter(
    (t) =>
      (!status || t.status === status) &&
      [t.title, t.ticket_id, t.description, t.category]
        .join(" ")
        .toLowerCase()
        .includes(search.toLowerCase()),
  );
  return (
    <>
      <div className="row">
        <p>Synthetic application data · Search and filter this page</p>
        <button className="primary" onClick={() => open("new")}>
          <Plus size={16} />
          New ticket
        </button>
      </div>
      <Card>
        <div className="filters mb-4">
          <label>
            Search tickets
            <input
              value={search}
              onChange={(e) => find(e.target.value)}
              placeholder="Title, ID or category"
            />
          </label>
          <Select
            label="Status"
            blank="All statuses"
            options={Object.keys(transitions)}
            value={status}
            onChange={(e) => filter(e.target.value)}
          />
        </div>
        {data ? (
          <>
            <Table
              headers={["Ticket", "Category", "Priority", "Status", "Engineer"]}
              rows={items.map((t) => [
                <button className="link" onClick={() => open(t.ticket_id)}>
                  {t.title}
                </button>,
                t.category,
                t.priority,
                <span className="badge">{t.status}</span>,
                t.engineer_id || "Unassigned",
              ])}
            />
            <Pager result={data} setPage={setPage} />
          </>
        ) : (
          <Wait error={error} />
        )}
      </Card>
      {id && (
        <Panel
          title={id === "new" ? "New demo ticket" : "Ticket details"}
          close={() => open(null)}
        >
          {id === "new" ? (
            <TicketForm done={done} />
          ) : (
            <Edit id={id} done={done} />
          )}
        </Panel>
      )}
    </>
  );
}
