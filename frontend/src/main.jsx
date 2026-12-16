import { createRoot } from "react-dom/client";
import { useState } from "react";
import {
  BrowserRouter,
  Routes,
  Route,
  NavLink,
  Link,
  useLocation,
  Navigate,
} from "react-router-dom";
import {
  LayoutDashboard,
  Ticket,
  History,
  ChartColumn,
  FlaskConical,
  BrainCircuit,
  MessagesSquare,
  Server,
  Layers3,
  Menu,
  ChevronRight,
  PanelLeft,
  RefreshCw,
} from "lucide-react";
import { Dashboard, Analytics } from "./Dashboard";
import { Tickets, Incidents } from "./Records";
import { Lab, Performance, System } from "./Models";
import { Card, useData } from "./ui";
import "@fontsource/inter/latin-400.css";
import "@fontsource/inter/latin-500.css";
import "@fontsource/inter/latin-600.css";
import "@fontsource/inter/latin-700.css";
import "./style.css";

function Assistant() {
  return (
    <Card title="Knowledge assistant">
      <p>
        Planned for Prompt 9. The knowledge assistant has not yet been
        integrated.
      </p>
    </Card>
  );
}
const pages = [
  ["/", "Dashboard", LayoutDashboard, Dashboard, "Workspace"],
  ["/tickets", "Live tickets", Ticket, Tickets],
  ["/incidents", "Incident explorer", History, Incidents],
  ["/analytics", "Business analytics", ChartColumn, Analytics],
  ["/lab", "Prediction lab", FlaskConical, Lab, "Intelligence"],
  ["/models", "Model performance", BrainCircuit, Performance],
  ["/assistant", "AI assistant", MessagesSquare, Assistant],
  ["/system", "System status", Server, System, "System"],
];
function App() {
  const { pathname } = useLocation();
  const [menu, toggle] = useState(false);
  const [revision, reload] = useState(0);
  const { data, error } = useData("/health", pathname + revision);
  const title = pages.find(([path]) => pathname === path)?.[1];
  return (
    <div className={menu ? "shell expanded" : "shell"}>
      {menu && (
        <button
          className="shade"
          aria-label="Dismiss navigation"
          onClick={() => toggle(false)}
        />
      )}
      <aside>
        <Link className="brand" to="/" onClick={() => toggle(false)}>
          <span>
            <Layers3 size={23} />
          </span>
          Resolve<span>IQ</span>
        </Link>
        <nav>
          {pages.map(([path, name, Icon, , section]) => (
            <div key={path}>
              {section && <h4>{section}</h4>}
              <NavLink
                to={path}
                onClick={() => {
                  toggle(false);
                  window.scrollTo(0, 0);
                }}
              >
                <Icon size={18} />
                {name}
              </NavLink>
            </div>
          ))}
        </nav>
        <div className="profile">
          <b>IT</b>
          <div>
            IT operations<small>Local workspace</small>
          </div>
        </div>
      </aside>
      <main>
        <header>
          <button
            className="plain"
            aria-label="Toggle navigation"
            onClick={() => toggle(!menu)}
          >
            <Menu className="mobile" size={21} />
            <PanelLeft className="desktop" size={18} />
          </button>
          <span className="crumb">
            Workspace <ChevronRight size={14} />
          </span>
          {title}
          <Link
            to="/system"
            className={"health " + (data?.status === "healthy" ? "good" : "")}
          >
            <i />
            {error
              ? "Offline"
              : data?.status === "healthy"
                ? "System healthy"
                : data?.status || "Checking"}
          </Link>
          <button
            aria-label="Refresh data"
            className="plain"
            onClick={() => reload(revision + 1)}
          >
            <RefreshCw size={16} />
          </button>
        </header>
        <div className="content">
          <h1>{pathname === "/" ? "Executive dashboard" : title}</h1>
          <Routes key={revision}>
            {pages.map(([path, , , Page]) => (
              <Route key={path} path={path} element={<Page />} />
            ))}
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </div>
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")).render(
  <BrowserRouter>
    <App />
  </BrowserRouter>,
);
