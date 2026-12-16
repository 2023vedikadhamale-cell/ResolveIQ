import { useState } from "react";
import { Card, Facts, Select, Table, Wait, useData } from "./ui";
import { fmt, human, send } from "./api";
const names = {
  ticket: "Ticket category",
  sla: "Recorded SLA flag",
  duration: "Resolution time",
};
const levels = ["1 - High", "2 - Medium", "3 - Low"];
function Predict({ task, example }) {
  const [result, set] = useState(null);
  const [error, fail] = useState("");
  const [busy, run] = useState(false);
  async function submit(e) {
    e.preventDefault();
    const body = Object.fromEntries(
      [...new FormData(e.target)].filter(([, v]) => v),
    );
    for (const k of [
      "initial_month",
      "initial_opening_hour",
      "initial_day_of_week",
    ])
      if (body[k]) body[k] = Number(body[k]);
    run(true);
    fail("");
    set(null);
    try {
      set(
        await send(
          "/predict/" +
            { ticket: "category", duration: "resolution", sla: "sla" }[task],
          body,
        ),
      );
    } catch (e) {
      fail(e.message);
    } finally {
      run(false);
    }
  }
  return (
    <Card title={names[task]}>
      <form onSubmit={submit} className="fields" onChange={() => set(null)}>
        {task === "ticket" ? (
          <label>
            Technical complaint
            <textarea name="text" required defaultValue={example} />
          </label>
        ) : (
          <>
            <small>
              Use only values known at opening. Leave unavailable fields blank.
            </small>
            {["priority", "impact", "urgency"].map((k) => (
              <Select
                key={k}
                label={human(k)}
                blank="Unknown"
                name={"initial_" + k}
                defaultValue={example["initial_" + k]}
                options={
                  k === "priority"
                    ? ["1 - Critical", "2 - High", "3 - Moderate", "4 - Low"]
                    : levels
                }
              />
            ))}
            {["opening_hour", "day_of_week", "month"].map((k, i) => (
              <label key={k}>
                {
                  [
                    "Opening hour (0–23)",
                    "Weekday (Monday = 0)",
                    "Month (1–12)",
                  ][i]
                }
                <input
                  name={"initial_" + k}
                  type="number"
                  min={i === 2 ? 1 : 0}
                  max={[23, 6, 12][i]}
                  defaultValue={example["initial_" + k]}
                />
              </label>
            ))}
          </>
        )}
        <button disabled={busy} className="primary">
          {busy ? "Predicting…" : "Run prediction"}
        </button>
      </form>
      {error && <p role="alert">{error}</p>}
      {result && (
        <article role="status">
          <strong>
            {task === "ticket"
              ? result.predicted_category
              : task === "sla"
                ? String(result.predicted_recorded_sla_indicator)
                : fmt(result.predicted_resolution_hours) +
                  " hours · " +
                  fmt(result.predicted_resolution_hours / 24) +
                  " days"}
          </strong>
          <p>{result.limitations}</p>
          <small>{result.model_version}</small>
        </article>
      )}
    </Card>
  );
}
export function Lab() {
  const { data, error } = useData("/models/examples");
  return data ? (
    <div className="models">
      {Object.keys(names).map((k) => (
        <Predict key={k} task={k} example={data[k].request} />
      ))}
    </div>
  ) : (
    <Wait error={error} />
  );
}
function Scores({ test, base }) {
  const labels = test.labels || ["False", "True"];
  return (
    <>
      <Table
        headers={["Held-out metric", "Selected", "Baseline"]}
        rows={Object.entries(test)
          .filter(([, v]) => typeof v === "number")
          .map(([k, v]) => [human(k), fmt(v, 4), fmt(base[k], 4)])}
      />
      {test.confusion_matrix && (
        <details>
          <summary>Confusion matrix · actual rows, predicted columns</summary>
          <Table
            headers={["Actual", ...labels]}
            rows={test.confusion_matrix.map((r, i) => [labels[i], ...r])}
          />
        </details>
      )}
    </>
  );
}
export function Performance() {
  const { data, error } = useData([
    "/models",
    "/models/metrics",
    "/models/examples",
  ]);
  if (!data) return <Wait error={error} />;
  const [models, metrics, examples] = data;
  return Object.entries(names).map(([k, name]) => {
    const m = metrics[k],
      score = k === "ticket" ? "mean_macro_f1" : m.selection;
    return (
      <Card key={k} title={name + " · " + m.winner}>
        <small>{models[k].available ? models[k].version : "Unavailable"}</small>
        <p>{models[k].limitations}</p>
        {k === "sla" && (
          <p>
            Correctly identified {m.test.confusion_matrix[0][0]} of{" "}
            {fmt(m.test.confusion_matrix[0].reduce((a, b) => a + b))} recorded
            False cases.
          </p>
        )}
        <h3>Validation comparison</h3>
        <Table
          headers={["Algorithm", human(score)]}
          rows={Object.entries(m.validation).map(([a, v]) => [
            a,
            fmt(v[score], 4),
          ])}
        />
        {k === "ticket" ? (
          ["published", "controlled"].map((s) => (
            <div key={s}>
              <h3>
                {s === "published"
                  ? "Published test"
                  : "Overlap-controlled test"}
              </h3>
              <Scores test={m.test[s]} base={m.baseline_test[s]} />
            </div>
          ))
        ) : (
          <>
            <h3>Held-out performance</h3>
            <Scores test={m.test} base={m.baseline_test} />
            <details>
              <summary>Permutation importance · validation</summary>
              <Facts data={m.permutation_importance} />
            </details>
          </>
        )}
        <details>
          <summary>Example input</summary>
          <pre>{JSON.stringify(examples[k].request, null, 2)}</pre>
        </details>
      </Card>
    );
  });
}
export function System() {
  const { data, error } = useData(["/health", "/system/info"]);
  if (!data)
    return error ? (
      <Card title="Backend unavailable">
        <Wait error={error} />
      </Card>
    ) : (
      <Wait />
    );
  const [health, info] = data;
  return (
    <>
      <Card title={"Backend connected · " + health.status}>
        <Facts data={info} />
      </Card>
      <Card title="Databases">
        <Facts data={health.databases} />
      </Card>
      <Card title="Model availability">
        <Table
          headers={["Model", "Available", "Version"]}
          rows={Object.entries(health.models).map(([k, v]) => [
            names[k],
            String(v.available),
            v.version,
          ])}
        />
      </Card>
      <Card title="Reports">
        <Facts data={health.reports} />
      </Card>
    </>
  );
}
