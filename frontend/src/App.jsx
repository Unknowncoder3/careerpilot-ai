import { useEffect, useState } from "react";
import {
  Activity, BriefcaseBusiness, BrainCircuit, Mail, Search, Settings,
  Users, Bell, ArrowUpRight, RefreshCw, CircleUserRound, Upload, Save,
  FileText, Sparkles, CheckCircle2
} from "lucide-react";
import {
  analyzeResume, fetchCandidateProfile, fetchCandidateSkills, fetchHealth,
  updateCandidateProfile, uploadResume
} from "./api";

const navigation = [
  { label: "Overview", icon: Activity }, { label: "My Profile", icon: CircleUserRound },
  { label: "Job Discovery", icon: BriefcaseBusiness }, { label: "Recruiters", icon: Users },
  { label: "Email Intelligence", icon: Mail }, { label: "Applications", icon: Search },
  { label: "Settings", icon: Settings },
];

function App() {
  const [health, setHealth] = useState("checking");
  const [candidate, setCandidate] = useState(null);
  const [skills, setSkills] = useState([]);
  const [active, setActive] = useState("Overview");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function loadDashboard() {
    setError("");
    try {
      const [healthData, candidateData, skillData] = await Promise.all([
        fetchHealth(), fetchCandidateProfile(), fetchCandidateSkills(),
      ]);
      setHealth(healthData.status);
      setCandidate(candidateData);
      setSkills(skillData);
    } catch {
      setHealth("unavailable");
      setError("Could not connect to the API. Start the backend and refresh this page.");
    }
  }

  useEffect(() => { loadDashboard(); }, []);

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand"><div className="brand-mark"><BrainCircuit size={23} /></div><div><strong>CareerPilot</strong><span>AI CAREER ASSISTANT</span></div></div>
        <div className="nav-label">WORKSPACE</div>
        <nav className="nav flex-column">
          {navigation.map(({ label, icon: Icon }) => (
            <button key={label} className={`nav-link ${active === label ? "active" : ""}`} onClick={() => { setActive(label); setNotice(""); }}>
              <Icon size={18} /> <span>{label}</span>
            </button>
          ))}
        </nav>
        <div className="sidebar-footer"><div className="avatar">CP</div><div><strong>{candidate?.full_name || "Candidate"}</strong><span>Personal workspace</span></div></div>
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
        {notice && <div className="alert alert-success">{notice}</div>}

        {active === "Overview" && <>
          <section className="welcome-panel"><div><span className="eyebrow light">CAREERPILOT AI · CANDIDATE INTELLIGENCE</span><h2>Make your next career move<br />with better intelligence.</h2><p>Your profile and resume now become the foundation for job matching.</p></div><div className="welcome-icon"><BrainCircuit size={74} strokeWidth={1.2} /></div></section>
          <section className="stats-grid">
            <Stat icon={BriefcaseBusiness} label="Matched jobs" value="—" note="Job ingestion is next" />
            <Stat icon={Users} label="Relevant recruiters" value="—" note="Recruiter intelligence planned" />
            <Stat icon={Sparkles} label="Detected skills" value={String(skills.length)} note="Extracted from your resume" />
            <Stat icon={Activity} label="Applications" value="—" note="Tracking module planned" />
          </section>
          <section className="content-grid">
            <div className="panel profile-panel"><div className="panel-heading"><div><span className="eyebrow">CANDIDATE</span><h3>Your profile</h3></div><CircleUserRound size={21} /></div>
              {candidate ? <><h4>{candidate.full_name}</h4><p className="muted">{candidate.headline || "Add a professional headline."}</p>
                <div className="detail-row"><span>Education</span><strong>{candidate.education || "Not added yet"}</strong></div>
                <div className="detail-row"><span>Experience</span><strong>{candidate.experience_level}</strong></div>
                <div className="detail-row"><span>Target roles</span><strong>{candidate.preferred_roles}</strong></div>
                <div className="detail-row"><span>Locations</span><strong>{candidate.preferred_locations}</strong></div>
                <button className="btn btn-sm btn-outline-primary mt-3" onClick={() => setActive("My Profile")}>Edit profile</button>
              </> : <p className="muted">Loading candidate profile…</p>}
            </div>
            <div className="panel roadmap-panel"><div className="panel-heading"><div><span className="eyebrow">UP NEXT</span><h3>Build progress</h3></div><ArrowUpRight size={20} /></div>
              <RoadmapItem done label="Project foundation and API" /><RoadmapItem done label="Candidate profile data model" /><RoadmapItem done label="Resume text extraction and skills" /><RoadmapItem label="Gmail job-email intelligence" /><RoadmapItem label="Job matching engine" /><RoadmapItem label="Recruiter intelligence" />
            </div>
          </section>
        </>}

        {active === "My Profile" && candidate && <ProfileEditor candidate={candidate} skills={skills} onSaved={async (message) => { setNotice(message); await loadDashboard(); }} />}

        {active !== "Overview" && active !== "My Profile" && <div className="panel placeholder-panel"><div className="placeholder-icon"><Settings size={28} /></div><h3>{active} is coming in a later milestone</h3><p>This section will be connected as its integration and data model are implemented.</p><button className="btn btn-outline-primary" onClick={() => setActive("Overview")}>Back to overview</button></div>}
        <div className="footer-note">CareerPilot AI is in early development. External messages and job applications always require your approval.</div>
      </main>
    </div>
  );
}

function ProfileEditor({ candidate, skills, onSaved }) {
  const [form, setForm] = useState({
    full_name: candidate.full_name || "", headline: candidate.headline || "",
    email: candidate.email || "", phone: candidate.phone || "",
    education: candidate.education || "", experience_level: candidate.experience_level || "fresher",
    preferred_roles: candidate.preferred_roles || "", preferred_locations: candidate.preferred_locations || "",
    minimum_monthly_salary: candidate.minimum_monthly_salary ?? "",
  });
  const [busy, setBusy] = useState(false);
  const [resumeBusy, setResumeBusy] = useState(false);
  const [resumeResult, setResumeResult] = useState(null);
  const [localError, setLocalError] = useState("");
  const [file, setFile] = useState(null);

  function change(event) {
    setForm(current => ({ ...current, [event.target.name]: event.target.value }));
  }
  async function save(event) {
    event.preventDefault(); setBusy(true); setLocalError("");
    try {
      await updateCandidateProfile({ ...form, minimum_monthly_salary: form.minimum_monthly_salary === "" ? null : Number(form.minimum_monthly_salary) });
      await onSaved("Candidate profile saved.");
    } catch (err) {
      setLocalError(err.response?.data?.detail || "Could not save profile. Check the email and other fields.");
    } finally { setBusy(false); }
  }
  async function processResume() {
    if (!file) return;
    setResumeBusy(true); setLocalError(""); setResumeResult(null);
    try {
      const uploaded = await uploadResume(file);
      const result = await analyzeResume(uploaded.id);
      setResumeResult(result);
      await onSaved("Resume uploaded and analysed. Detected skills have been added to your profile.");
    } catch (err) {
      setLocalError(err.response?.data?.detail || "Resume processing failed.");
    } finally { setResumeBusy(false); }
  }

  return <div className="profile-workspace">
    <form className="panel editor-panel" onSubmit={save}>
      <div className="panel-heading"><div><span className="eyebrow">YOUR INFORMATION</span><h3>Candidate profile</h3></div><Save size={20} /></div>
      {localError && <div className="alert alert-danger">{localError}</div>}
      <div className="form-grid">
        <Field label="Full name" name="full_name" value={form.full_name} onChange={change} required />
        <Field label="Professional headline" name="headline" value={form.headline} onChange={change} />
        <Field label="Email" name="email" type="email" value={form.email} onChange={change} />
        <Field label="Phone" name="phone" value={form.phone} onChange={change} />
        <Field label="Education" name="education" value={form.education} onChange={change} placeholder="B.Tech, Computer Science and Business Systems" />
        <div className="field"><label>Experience level</label><select className="form-select" name="experience_level" value={form.experience_level} onChange={change}><option value="fresher">Fresher</option><option value="intern">Internship</option><option value="0-1 years">0–1 years</option><option value="1-3 years">1–3 years</option><option value="3-5 years">3–5 years</option><option value="5+ years">5+ years</option></select></div>
        <Field label="Target roles (comma separated)" name="preferred_roles" value={form.preferred_roles} onChange={change} />
        <Field label="Preferred locations" name="preferred_locations" value={form.preferred_locations} onChange={change} />
        <Field label="Minimum monthly salary (₹)" name="minimum_monthly_salary" type="number" value={form.minimum_monthly_salary} onChange={change} />
      </div>
      <button className="btn btn-primary mt-3" disabled={busy}><Save size={16} className="me-2" />{busy ? "Saving…" : "Save profile"}</button>
    </form>

    <div className="panel resume-panel">
      <div className="panel-heading"><div><span className="eyebrow">RESUME INTELLIGENCE</span><h3>Upload and analyse resume</h3></div><FileText size={21} /></div>
      <p className="muted">Upload a text-based PDF or DOCX. CareerPilot extracts text and detects known skills using a transparent keyword baseline.</p>
      <div className="upload-row"><input className="form-control" type="file" accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document" onChange={e => setFile(e.target.files?.[0] || null)} /><button className="btn btn-primary" disabled={!file || resumeBusy} onClick={processResume}><Upload size={16} className="me-1" />{resumeBusy ? "Analysing…" : "Analyse"}</button></div>
      <small className="text-secondary d-block mt-2">Maximum size: 10 MB. Scanned image-only PDFs require OCR, not included yet.</small>
      {resumeResult && <div className="analysis-result mt-3"><div className="d-flex align-items-center gap-2 mb-2"><CheckCircle2 size={18} className="text-success" /><strong>Resume analysed</strong></div><p className="muted">{resumeResult.text_characters.toLocaleString()} characters extracted</p><div className="skill-list">{resumeResult.detected_skills.map(skill => <span className="skill-chip" key={skill}>{skill}</span>)}</div><details className="mt-3"><summary>View extracted text preview</summary><pre className="resume-preview">{resumeResult.extracted_text_preview}</pre></details></div>}
      <div className="skills-section"><h4>Skills on your profile <span>{skills.length}</span></h4>{skills.length ? <div className="skill-list">{skills.map(skill => <span className="skill-chip" key={skill.id}>{skill.name}</span>)}</div> : <p className="muted">No skills detected yet. Upload your resume to get started.</p>}</div>
    </div>
  </div>;
}

function Field({ label, name, value, onChange, type = "text", placeholder, required = false }) {
  return <div className="field"><label htmlFor={name}>{label}</label><input id={name} className="form-control" name={name} type={type} value={value} onChange={onChange} placeholder={placeholder} required={required} /></div>;
}
function Stat({ icon: Icon, label, value, note }) {
  return <div className="stat-card"><div className="stat-top"><span>{label}</span><Icon size={19} /></div><strong>{value}</strong><small>{note}</small></div>;
}
function RoadmapItem({ done = false, label }) {
  return <div className="roadmap-item"><span className={done ? "check done" : "check"}>{done ? "✓" : ""}</span><span>{label}</span><small>{done ? "READY" : "PLANNED"}</small></div>;
}
export default App;
