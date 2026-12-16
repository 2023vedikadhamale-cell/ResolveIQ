import { useState } from "react";
import {
  AreaChart,
  Area,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  BarChart,
  Bar,
  PieChart,
  Pie,
} from "recharts";
import {
  Layers,
  Activity,
  Clock3,
  CircleCheck,
  CalendarDays,
} from "lucide-react";
import { Card, useData, Wait, Facts, Table } from "./ui";
import { fmt, pct, human } from "./api";
import results from "../../business-intelligence/sql_results.json";

const blue = "#316cf4";
function Bars({ items, field, measure = "incidents", limit = 7 }) {
  const [all, set] = useState(false);
  const rows = all ? items : items.slice(0, limit);
  return (
    <>
      {items.length > limit && (
        <button className="link" onClick={() => set(!all)}>
          {all ? "Show fewer" : "View all " + items.length}
        </button>
      )}
      <ResponsiveContainer
        width="100%"
        height={Math.max(190, rows.length * 34)}
      >
        <BarChart layout="vertical" data={rows} margin={{ right: 42 }}>
          <XAxis type="number" hide />
          <YAxis type="category" dataKey={field} width={103} interval={0} />
          <Tooltip cursor={{ fill: "#eff5ff" }} formatter={(v) => fmt(v)} />
          <Bar
            isAnimationActive={false}
            dataKey={measure}
            fill={blue}
            radius={[0, 5, 5, 0]}
            barSize={14}
            label={{
              position: "right",
              formatter: (v) => fmt(v, 1),
              fontSize: 11,
            }}
          />
        </BarChart>
      </ResponsiveContainer>
    </>
  );
}
function Charts({ h }) {
  const [daily, setDaily] = useState(false);
  const s = h.summary;
  const flags = h.recorded_sla_distribution.map((x) => ({
    name:
      x.recorded_flag === 1
        ? "True"
        : x.recorded_flag === 0
          ? "False"
          : "Unknown",
    value: x.incidents,
    fill: x.recorded_flag === 1 ? blue : "#a3ceff",
  }));
  const trend = daily ? h.daily_intake : h.monthly_intake;
  return (
    <>
      <div className="pair">
        <Card
          title="Incident volume"
          action={
            <select
              aria-label="Trend interval"
              value={daily ? "Daily" : "Monthly"}
              onChange={(e) => setDaily(e.target.value === "Daily")}
            >
              <option>Monthly</option>
              <option>Daily</option>
            </select>
          }
        >
          <ResponsiveContainer width="100%" height={250}>
            <AreaChart
              data={trend}
              margin={{ top: 15, right: 18, left: -10, bottom: 5 }}
            >
              <defs>
                <linearGradient id="wash" x1="0" y1="0" x2="0" y2="1">
                  <stop stopColor={blue} stopOpacity=".26" />
                  <stop offset="100%" stopColor={blue} stopOpacity=".02" />
                </linearGradient>
              </defs>
              <CartesianGrid vertical={false} strokeDasharray="4 4" />
              <XAxis
                dataKey={daily ? "day" : "month"}
                tickFormatter={(v) =>
                  new Date(
                    v + (daily ? "T00:00" : "-01T00:00"),
                  ).toLocaleDateString("en-US", {
                    month: "short",
                    ...(daily ? { day: "numeric" } : {}),
                  })
                }
                minTickGap={14}
                dy={9}
              />
              <YAxis tickFormatter={(n) => (n >= 1000 ? n / 1000 + "k" : n)} />
              <Tooltip formatter={(v) => fmt(v)} />
              <Area
                isAnimationActive={false}
                type="monotone"
                dataKey="incidents"
                stroke={blue}
                strokeWidth={2.6}
                fill="url(#wash)"
                dot={daily ? false : { r: 3, fill: "white", strokeWidth: 2 }}
              />
            </AreaChart>
          </ResponsiveContainer>
        </Card>
        <Card title="Recorded SLA outcomes">
          <div className="sla-chart">
            <ResponsiveContainer width="100%" height={187}>
              <PieChart>
                <Pie
                  isAnimationActive={false}
                  data={flags}
                  dataKey="value"
                  innerRadius={65}
                  outerRadius={84}
                  startAngle={90}
                  endAngle={-270}
                  paddingAngle={2}
                />
                <Tooltip formatter={(v) => fmt(v)} />
              </PieChart>
            </ResponsiveContainer>
            <div>
              <strong>{pct(s.recorded_true_rate)}</strong>
              <small>Recorded True</small>
            </div>
          </div>
          <div className="legend">
            {flags.map((f) => (
              <span key={f.name}>
                <i style={{ background: f.fill }} />
                {f.name} <b>{fmt(f.value)}</b>
              </span>
            ))}
          </div>
          <small className="block text-center mt-3">
            Contractual compliance is unverified.
          </small>
        </Card>
      </div>
      <div className="grid2">
        <Card title="Incidents by priority">
          <Bars items={h.priority_distribution} field="opening_priority" />
        </Card>
        <Card title="Opening categories">
          <Bars items={h.category_distribution} field="opening_category" />
        </Card>
        <Card title="Support group workload">
          <Bars items={h.support_group_workload} field="opening_group" />
        </Card>
        <Card title="Resolution time · hours">
          <Bars
            items={["25%", "50%", "75%", "90%", "95%", "99%"].map((k) => ({
              percentile: k,
              hours: h.resolution[k],
            }))}
            field="percentile"
            measure="hours"
          />
          <small>
            Percentiles across {fmt(h.resolution.count)} measured durations
          </small>
        </Card>
      </div>
    </>
  );
}
function Insights({ items }) {
  return (
    <Card title="Business insights">
      {items.map((x) => (
        <details key={x.observation}>
          <summary>{x.observation}</summary>
          <p>
            {x.evidence} {x.implication}
          </p>
          <p>{x.action}</p>
          <small>{x.limitation}</small>
        </details>
      ))}
    </Card>
  );
}
export function Dashboard() {
  const { data, error } = useData("/dashboard");
  if (!data) return <Wait error={error} />;
  const h = data.historical,
    s = h.summary;
  const cards = [
    ["Total incidents", fmt(s.total_incidents), Layers],
    ["Incident events", fmt(s.total_events), Activity],
    ["Avg. resolution", fmt(s.average_resolution_hours) + " h", Clock3],
    ["Recorded SLA True", pct(s.recorded_true_rate), CircleCheck],
  ];
  const month = (v) =>
    new Date(v + "-01T00:00").toLocaleString("en-US", {
      month: "short",
      year: "numeric",
    });
  return (
    <>
      <div className="row intro">
        <p>Historical incident performance · UCI 498</p>
        <span className="date">
          <CalendarDays size={15} />
          {month(h.monthly_intake[0].month)} –{" "}
          {month(h.monthly_intake.at(-1).month)}
        </span>
      </div>
      <div className="metrics">
        {cards.map(([label, value, Icon], i) => (
          <Card key={label}>
            <div className={"icon color" + i}>
              <Icon size={21} />
            </div>
            <div>
              <small>{label}</small>
              <strong>{value}</strong>
            </div>
          </Card>
        ))}
      </div>
      <Charts h={h} />
      <div className="strip card">
        Median resolution <b>{fmt(s.median_resolution_hours)} h</b> Ever
        reopened <b>{pct(s.ever_reopened_rate)}</b> Average reassignments{" "}
        <b>{fmt(s.average_reassignments)}</b>
      </div>
      <Insights items={data.insights} />
      <Card title="Synthetic demo · live tickets">
        <p>{data.synthetic.live.active_records} unarchived tickets</p>
      </Card>
    </>
  );
}
const paths = [
  "overview",
  "trends",
  "trends?interval=daily",
  "priorities",
  "categories",
  "support-groups",
  "resolution",
  "sla",
  "statistics",
  "insights",
].map((k) => "/analytics/" + k);
export function Analytics() {
  const { data, error } = useData(paths);
  if (!data) return <Wait error={error} />;
  const [
    summary,
    monthly,
    daily,
    priority,
    category,
    groups,
    resolution,
    sla,
    stats,
    insights,
  ] = data;
  return (
    <>
      <p>
        UCI historical incidents · Opening groups measure intake volume. Sparse
        later months limit trend comparisons.
      </p>
      <Charts
        h={{
          summary,
          monthly_intake: monthly.items,
          daily_intake: daily.items,
          priority_distribution: priority.items,
          category_distribution: category.items,
          support_group_workload: groups.items,
          resolution: resolution.summary,
          recorded_sla_distribution: sla.items,
        }}
      />
      <Card title="Reassignments and resolution">
        <p>
          Phase 3 SQL snapshot · Missing durations cluster among incidents with
          zero reassignments. Association does not establish causation.
        </p>
        <Table
          headers={["Reassignments", "Incidents", "Measured", "Mean hours"]}
          rows={results.reassignments_and_duration.map((r) => [
            r.reassignments,
            fmt(r.incidents),
            fmt(r.measured),
            fmt(r.mean_hours),
          ])}
        />
      </Card>
      <Card title="Statistical analysis">
        {Object.entries(stats.tests).map(([k, v]) => (
          <details key={k}>
            <summary>{human(k)}</summary>
            <Facts data={v} />
          </details>
        ))}
      </Card>
      <Insights items={insights.items} />
    </>
  );
}
