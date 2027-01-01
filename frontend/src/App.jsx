import { useEffect, useState } from "react";
import {
  Activity, BriefcaseBusiness, BrainCircuit, Mail, Search, Settings,
  Users, Bell, ArrowUpRight, RefreshCw, CircleUserRound
} from "lucide-react";
import { fetchCandidateProfile, fetchHealth } from "./api";

const navigation = [
  { label: "Overview", icon: Activity },
  { label: "My Profile", icon: CircleUserRound },
  { label: "Job Discovery", icon: BriefcaseBusiness },
  { label: "Recruiters", icon: Users },
  { label: "Email Intelligence", icon: Mail },
  { label: "Applications", icon: Search },
  { label: "Settings", icon: Settings },
];

function App() {
  const [health, setHealth] = useState("checking");
  const [candidate, setCandidate] = useState(null);
  const [active, setActive] = useState("Overview");
  const [error, setError] = useState("");

  async function loadDashboard() {
    setError("");
    try {
      const [healthData, candidateData] = await Promise.all([
        fetchHealth(), fetchCandidateProfile(),
      ]);
      setHealth(healthData.status);
      setCandidate(candidateData);
    } catch {
      setHealth("unavailable");
      setError("Could not connect to the API. Start the backend and refresh this page.");
    }
  }

  useEffect(() => { loadDashboard(); }, []);

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark"><BrainCircuit size={23} /></div>
          <div><strong>CareerPilot</strong><span>AI CAREER ASSISTANT</span></div>
        </div>
        <div className="nav-label">WORKSPACE</div>
        <nav className="nav flex-column">
          {navigation.map(({ label, icon: Icon }) => (
            <button key={label} className={`nav-link ${active === label ? "active" : ""}`}
              onClick={() => setActive(label)}>
              <Icon size={18} /> <span>{label}</span>
            </button>
          ))}
        </nav>
        <div className="sidebar-footer">
          <div className="avatar">CP</div>
          <div><strong>Candidate</strong><span>Personal workspace</span></div>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div><span className="eyebrow">YOUR CAREER WORKSPACE</span><h1>{active}</h1></div>
          <div className="top-actions">
            <span className={`status-pill ${health === "healthy" ? "online" : ""}`}><i /> API {health}</span>
            <button className="icon-button" aria-label="Notifications"><Bell size={19} /></button>
            <button className="icon-button" onClick={loadDashboard} aria-label="Refresh"><RefreshCw size={18} /></button>
          </div>
        </header>

        {error && <div className="alert alert-warning">{error}</div>}

        {active === "Overview" ? (
          <>
            <section className="welcome-panel">
              <div>
                <span className="eyebrow light">CAREERPILOT AI · MVP FOUNDATION</span>
                <h2>Make your next career move<br />with better intelligence.</h2>
                <p>Your job search, recruiter conversations and applications — organised in one workspace.</p>
              </div>
              <div className="welcome-icon"><BrainCircuit size={74} strokeWidth={1.2} /></div>
            </section>
            <section className="stats-grid">
              <Stat icon={BriefcaseBusiness} label="Matched jobs" value="—" note="Job ingestion coming next" />
              <Stat icon={Users} label="Relevant recruiters" value="—" note="Recruiter intelligence planned" />
              <Stat icon={Mail} label="Emails analysed" value="—" note="Gmail integration planned" />
              <Stat icon={Activity} label="Applications" value="—" note="Tracking module planned" />
            </section>
            <section className="content-grid">
              <div className="panel profile-panel">
                <div className="panel-heading"><div><span className="eyebrow">CANDIDATE</span><h3>Your profile</h3></div><CircleUserRound size={21} /></div>
                {candidate ? <>
                  <h4>{candidate.full_name}</h4>
                  <p className="muted">{candidate.headline || "Add a professional headline to your profile."}</p>
                  <div className="detail-row"><span>Education</span><strong>{candidate.education || "Not added yet"}</strong></div>
                  <div className="detail-row"><span>Experience</span><strong>{candidate.experience_level}</strong></div>
                  <div className="detail-row"><span>Target roles</span><strong>{candidate.preferred_roles}</strong></div>
                  <div className="detail-row"><span>Locations</span><strong>{candidate.preferred_locations}</strong></div>
                </> : <p className="muted">Loading candidate profile…</p>}
              </div>
              <div className="panel roadmap-panel">
                <div className="panel-heading"><div><span className="eyebrow">UP NEXT</span><h3>Build progress</h3></div><ArrowUpRight size={20} /></div>
                <RoadmapItem done label="Project foundation and API" />
                <RoadmapItem done label="Candidate profile data model" />
                <RoadmapItem label="Resume parsing and editing" />
                <RoadmapItem label="Gmail job-email intelligence" />
                <RoadmapItem label="Job matching engine" />
                <RoadmapItem label="Recruiter intelligence" />
              </div>
            </section>
            <div className="footer-note">CareerPilot AI is in early development. No external messages or job applications are sent automatically.</div>
          </>
        ) : (
          <div className="panel placeholder-panel">
            <div className="placeholder-icon"><Settings size={28} /></div>
            <h3>{active} is being built</h3>
            <p>This section will be connected as the corresponding module is implemented.</p>
            <button className="btn btn-outline-primary" onClick={() => setActive("Overview")}>Back to overview</button>
          </div>
        )}
      </main>
    </div>
  );
}

function Stat({ icon: Icon, label, value, note }) {
  return <div className="stat-card"><div className="stat-top"><span>{label}</span><Icon size={19} /></div><strong>{value}</strong><small>{note}</small></div>;
}

function RoadmapItem({ done = false, label }) {
  return <div className="roadmap-item"><span className={done ? "check done" : "check"}>{done ? "✓" : ""}</span><span>{label}</span><small>{done ? "READY" : "PLANNED"}</small></div>;
}

export default App;
