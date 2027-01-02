import { useEffect, useState } from "react";
import {
  Activity, BriefcaseBusiness, BrainCircuit, Mail, Search, Settings,
  Users, Bell, ArrowUpRight, RefreshCw, CircleUserRound, Upload, Save,
  FileText, Sparkles, CheckCircle2
} from "lucide-react";
import {
  analyzeResume, fetchCandidateProfile, fetchCandidateSkills, fetchHealth,
  updateCandidateProfile, uploadResume, fetchJobs, createJob,
  fetchGmailStatus, fetchGmailEmails, syncGmail, disconnectGmail, gmailConnectUrl,
  fetchEmailOpportunities, reviewEmailOpportunity, convertEmailOpportunity, updateEmailOpportunity, fetchGmailEmailContent,
  fetchApplications, decideApplication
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

  useEffect(() => {
    loadDashboard();
    const params = new URLSearchParams(window.location.search);
    const gmailResult = params.get("gmail");
    if (gmailResult === "connected") {
      setActive("Email Intelligence");
      setNotice("Gmail connected successfully. You can now sync recent job-related emails.");
      window.history.replaceState({}, "", window.location.pathname);
    } else if (gmailResult) {
      setActive("Email Intelligence");
      setError("Gmail connection was not completed. Check OAuth settings and try again.");
      window.history.replaceState({}, "", window.location.pathname);
    }
  }, []);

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
              <RoadmapItem done label="Project foundation and API" /><RoadmapItem done label="Candidate profile data model" /><RoadmapItem done label="Resume text extraction and skills" /><RoadmapItem done label="Gmail read-only email intelligence" /><RoadmapItem done label="Explainable job matching engine" /><RoadmapItem label="Recruiter intelligence" />
            </div>
          </section>
        </>}

        {active === "My Profile" && candidate && <ProfileEditor candidate={candidate} skills={skills} onSaved={async (message) => { setNotice(message); await loadDashboard(); }} />}

        {active === "Job Discovery" && <JobDiscovery />}
        {active === "Email Intelligence" && <EmailIntelligence />}
        {active === "Applications" && <Applications />}
        {active !== "Overview" && active !== "My Profile" && active !== "Job Discovery" && active !== "Email Intelligence" && active !== "Applications" && <div className="panel placeholder-panel"><div className="placeholder-icon"><Settings size={28} /></div><h3>{active} is coming in a later milestone</h3><p>This section will be connected as its integration and data model are implemented.</p><button className="btn btn-outline-primary" onClick={() => setActive("Overview")}>Back to overview</button></div>}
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





function EmailIntelligence() {
  const [status, setStatus] = useState(null);
  const [emails, setEmails] = useState([]);
  const [opportunities, setOpportunities] = useState([]);
  const [category, setCategory] = useState("");
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [opportunityBusy, setOpportunityBusy] = useState("");
  const [campaignDetails, setCampaignDetails] = useState({});
  const [campaignBusy, setCampaignBusy] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [editingOpportunity, setEditingOpportunity] = useState("");
  const [opportunityDraft, setOpportunityDraft] = useState({ job_title: "", company: "", location: "", salary_hint: "", deadline_hint: "", apply_url: "", skills: "" });

  function startEditing(item) {
    setEditingOpportunity(item.id);
    setOpportunityDraft({ job_title: item.job_title || "", company: item.company || "", location: item.location || "", salary_hint: item.salary_hint || "", deadline_hint: item.deadline_hint || "", apply_url: item.apply_url || "", skills: (item.skills || []).join(", ") });
    setError(""); setNotice("");
  }

  async function saveOpportunityDetails(id) {
    setOpportunityBusy(id); setError(""); setNotice("");
    try {
      await updateEmailOpportunity(id, { ...opportunityDraft, skills: opportunityDraft.skills.split(",").map(value => value.trim()).filter(Boolean) });
      setEditingOpportunity("");
      setNotice("Opportunity details saved. You can now add it to Job Discovery.");
      await load();
    } catch (err) {
      setError(err.response?.data?.detail || "Could not save opportunity details.");
    } finally { setOpportunityBusy(""); }
  }

  async function load() {
    setLoading(true); setError("");
    try {
      const current = await fetchGmailStatus();
      setStatus(current);
      if (current.connected) {
        const [emailResult, opportunityResult] = await Promise.all([
          fetchGmailEmails({ category: category || undefined, limit: 100 }),
          fetchEmailOpportunities({ limit: 100 }),
        ]);
        setEmails(emailResult.items || []);
        setOpportunities(opportunityResult.items || []);
      } else {
        setEmails([]);
        setOpportunities([]);
      }
    } catch (err) {
      setError(err.response?.data?.detail || "Could not load Gmail integration status.");
    } finally { setLoading(false); }
  }
  useEffect(() => { load(); }, [category]);

  async function toggleCampaign(email) {
    if (campaignDetails[email.id]) {
      setCampaignDetails(current => ({ ...current, [email.id]: null }));
      return;
    }
    setCampaignBusy(email.id); setError("");
    try {
      const result = await fetchGmailEmailContent(email.id);
      setCampaignDetails(current => ({ ...current, [email.id]: result.bulk_drive || { type: "bulk_hiring_drive", company_details: "Not disclosed in the email", domains: [], locations: [], compensation: [], requires_hr_verification: true } }));
    } catch (err) {
      setError(err.response?.data?.detail || "Could not load placement-drive details.");
    } finally { setCampaignBusy(""); }
  }

  async function sync() {
    setSyncing(true); setError(""); setNotice("");
    try {
      const result = await syncGmail();
      setNotice("Sync complete: " + result.new_messages + " new emails analysed from " + result.fetched + " recent messages.");
      await load();
    } catch (err) {
      setError(err.response?.data?.detail || "Gmail sync failed. Check the backend logs.");
    } finally { setSyncing(false); }
  }
  async function disconnect() {
    if (!window.confirm("Disconnect Gmail from CareerPilot? Stored email summaries will remain in your local database.")) return;
    try {
      await disconnectGmail();
      setStatus({ connected: false });
      setEmails([]);
      setOpportunities([]);
      setNotice("Gmail disconnected. Previously imported email summaries were retained.");
    } catch (err) {
      setError(err.response?.data?.detail || "Could not disconnect Gmail.");
    }
  }
  async function updateOpportunity(id, statusValue) {
    setOpportunityBusy(id); setError(""); setNotice("");
    try {
      await reviewEmailOpportunity(id, statusValue);
      setNotice("Opportunity marked " + statusValue + ".");
      await load();
    } catch (err) {
      setError(err.response?.data?.detail || "Could not update opportunity.");
    } finally { setOpportunityBusy(""); }
  }
  async function addOpportunityToJobs(id) {
    setOpportunityBusy(id); setError(""); setNotice("");
    try {
      const result = await convertEmailOpportunity(id);
      setNotice(result.message || "Opportunity added to Job Discovery.");
      await load();
    } catch (err) {
      setError(err.response?.data?.detail || "Could not add this opportunity. Review the extracted details.");
    } finally { setOpportunityBusy(""); }
  }

  const categoryLabel = {
    job_alert: "Job alert", bulk_hiring_drive: "Bulk hiring drive", application_update: "Application update",
    recruiter_message: "Recruiter message", interview: "Interview",
    assessment: "Assessment", offer: "Offer", rejection: "Rejection",
    promotion: "Promotion", other: "Other"
  };
  return <div className="email-workspace">
    <section className="job-intro"><div><span className="eyebrow light">INBOX INTELLIGENCE</span><h2>Turn job emails into clear next steps.</h2><p>CareerPilot classifies career emails, extracts job details and prepares opportunities for your review.</p></div>
      {status?.connected ? <button className="btn btn-light" disabled={syncing} onClick={sync}><RefreshCw size={16} className="me-2"/>{syncing ? "Syncing…" : "Sync Gmail"}</button> : <a className="btn btn-light" href={gmailConnectUrl}><Mail size={16} className="me-2"/>Connect Gmail</a>}
    </section>
    {notice && <div className="alert alert-success mt-3">{notice}</div>}
    {error && <div className="alert alert-warning mt-3">{error}</div>}
    <section className="panel gmail-connection mt-3">
      <div className="panel-heading"><div><span className="eyebrow">ACCOUNT CONNECTION</span><h3>Gmail status</h3></div><Mail size={21}/></div>
      {loading ? <p className="muted">Checking connection…</p> : status?.connected ?
        <div className="gmail-connected"><span className="gmail-dot"/><div><strong>{status.email_address}</strong><span>Connected · Read-only access</span><small>{status.last_synced_at ? "Last synced: " + new Date(status.last_synced_at).toLocaleString() : "Not synced yet"}</small></div><button className="btn btn-sm btn-outline-secondary ms-auto" onClick={disconnect}>Disconnect</button></div> :
        <div className="gmail-not-connected"><div className="gmail-icon"><Mail size={23}/></div><div><strong>Gmail is not connected</strong><p>Connect your account to import the last 30 days of messages. CareerPilot requests Gmail read-only permission and never sends or deletes email.</p><a href={gmailConnectUrl}>Connect your Gmail account ↗</a></div></div>}
    </section>
    <section className="panel email-list-panel mt-3">
      <div className="email-list-header"><div><span className="eyebrow">INBOX ANALYSIS</span><h3>Detected career emails</h3></div><select className="form-select email-category-select" value={category} onChange={e => setCategory(e.target.value)}>
        <option value="">All categories</option><option value="job_alert">Job alerts</option><option value="bulk_hiring_drive">Bulk hiring drives</option><option value="recruiter_message">Recruiter messages</option><option value="application_update">Application updates</option><option value="interview">Interviews</option><option value="assessment">Assessments</option><option value="offer">Offers</option><option value="rejection">Rejections</option><option value="promotion">Promotions</option><option value="other">Other</option>
      </select></div>
      {!status?.connected ? <div className="empty-jobs"><Mail size={30}/><strong>Connect Gmail to begin</strong><span>Your imported messages will appear here after the first sync.</span></div> :
        loading ? <p className="muted">Loading emails…</p> : emails.length === 0 ? <div className="empty-jobs"><Mail size={30}/><strong>No matching emails found</strong><span>Run Sync Gmail or change the category filter.</span></div> :
        <div className="email-list">{emails.map(email => <article className="email-card" key={email.id}>
          <div className="email-card-top"><div><h4>{email.subject || "(No subject)"}</h4><span>{email.sender}</span></div><span className={"email-category email-" + email.category}>{categoryLabel[email.category] || "Other"}</span></div>
          <p>{email.snippet}</p>
          <div className="email-card-bottom"><span>{email.received_at ? new Date(email.received_at).toLocaleString() : "Date unavailable"}</span><span>Classification confidence: {email.confidence}%</span><strong>{email.suggested_action.replaceAll("_", " ")}</strong></div>
          {(email.job_title_hint || email.company_hint) && <div className="email-hints">{email.job_title_hint && <span>Role hint: {email.job_title_hint}</span>}{email.company_hint && <span>Company hint: {email.company_hint}</span>}</div>}
          {email.category === "bulk_hiring_drive" && <div className="mt-3">
            <button className="btn btn-sm btn-outline-primary" disabled={campaignBusy === email.id} onClick={() => toggleCampaign(email)}>{campaignBusy === email.id ? "Loading details…" : campaignDetails[email.id] ? "Hide drive details" : "View placement-drive details"}</button>
            {campaignDetails[email.id] && <div className="opportunity-facts mt-3">
              <span><b>Campaign</b>{campaignDetails[email.id].campaign_name || email.subject}</span>
              <span><b>Organiser</b>{campaignDetails[email.id].organiser || "Not identified"}</span>
              <span><b>Vacancies</b>{campaignDetails[email.id].vacancy_summary || "Bulk hiring; exact role count not specified"}</span>
              <span><b>Hiring domains</b>{(campaignDetails[email.id].domains || []).join(", ") || "Not listed"}</span>
              <span><b>Compensation</b>{(campaignDetails[email.id].compensation || []).join(" · ") || "Not disclosed"}</span>
              <span><b>Locations</b>{(campaignDetails[email.id].locations || []).join(", ") || "Not listed"}</span>
              <span><b>Joining</b>{campaignDetails[email.id].joining_timeline || "Not specified"}</span>
              <span><b>Company details</b>{campaignDetails[email.id].company_details || "Not disclosed in the email"}</span>
              <span><b>Next step</b>HR screening and company verification required before treating this as an individual vacancy.</span>
              {campaignDetails[email.id].community_url && <span><b>Community link</b><a href={campaignDetails[email.id].community_url} target="_blank" rel="noreferrer">Open original link ↗</a></span>}
            </div>}
          </div>}
        </article>)}</div>}
    </section>
    <section className="panel email-opportunities-panel mt-3">
      <div className="email-list-header"><div><span className="eyebrow">EXTRACTED JOB LEADS</span><h3>Opportunities from Gmail</h3><p className="muted mb-0">Review details before adding a vacancy to Job Discovery.</p></div><span className="result-count">{opportunities.filter(item => item.review_status === "pending").length} pending review</span></div>
      {!status?.connected ? <div className="empty-jobs"><Mail size={28}/><strong>Connect Gmail to extract opportunities</strong></div> :
        loading ? <p className="muted">Loading opportunities…</p> : opportunities.length === 0 ? <div className="empty-jobs"><BriefcaseBusiness size={28}/><strong>No structured job leads yet</strong><span>Sync job-alert emails. CareerPilot will extract available role, company, location and skills.</span></div> :
        <div className="email-opportunity-list">{opportunities.map(item => <article className="email-opportunity-card" key={item.id}>
          <div className="email-opportunity-header"><div><h4>{item.job_title || "Job title not confidently detected"}</h4><strong>{item.company || "Company not confidently detected"}</strong><span>{item.email_subject}</span></div><span className={"opportunity-status status-" + item.review_status}>{item.review_status}</span></div>
          <div className="opportunity-facts">{item.location && <span><b>Location</b>{item.location}</span>}{item.salary_hint && <span><b>Salary</b>{item.salary_hint}</span>}{item.deadline_hint && <span><b>Deadline</b>{item.deadline_hint}</span>}{item.skills?.length > 0 && <span><b>Skills</b>{item.skills.join(", ")}</span>}</div>
          {editingOpportunity === item.id && <div className="opportunity-edit-form">
            <div className="form-grid">
              <label>Job title<input className="form-control" value={opportunityDraft.job_title} onChange={e => setOpportunityDraft({ ...opportunityDraft, job_title: e.target.value })} placeholder="e.g. Data Analyst" /></label>
              <label>Company<input className="form-control" value={opportunityDraft.company} onChange={e => setOpportunityDraft({ ...opportunityDraft, company: e.target.value })} placeholder="Company name" /></label>
              <label>Location<input className="form-control" value={opportunityDraft.location} onChange={e => setOpportunityDraft({ ...opportunityDraft, location: e.target.value })} placeholder="e.g. Kolkata / Remote" /></label>
              <label>Salary<input className="form-control" value={opportunityDraft.salary_hint} onChange={e => setOpportunityDraft({ ...opportunityDraft, salary_hint: e.target.value })} placeholder="Optional" /></label>
              <label>Application deadline<input className="form-control" value={opportunityDraft.deadline_hint} onChange={e => setOpportunityDraft({ ...opportunityDraft, deadline_hint: e.target.value })} placeholder="Optional" /></label>
              <label>Application URL<input className="form-control" value={opportunityDraft.apply_url} onChange={e => setOpportunityDraft({ ...opportunityDraft, apply_url: e.target.value })} placeholder="https://..." /></label>
              <label className="form-grid-full">Skills (comma separated)<input className="form-control" value={opportunityDraft.skills} onChange={e => setOpportunityDraft({ ...opportunityDraft, skills: e.target.value })} placeholder="Python, SQL, Power BI" /></label>
            </div>
            <div className="d-flex gap-2 mt-3"><button className="btn btn-sm btn-primary" disabled={opportunityBusy === item.id || !opportunityDraft.job_title.trim() || !opportunityDraft.company.trim()} onClick={() => saveOpportunityDetails(item.id)}>{opportunityBusy === item.id ? "Saving…" : "Save details"}</button><button className="btn btn-sm btn-outline-secondary" onClick={() => setEditingOpportunity("")}>Cancel</button></div>
          </div>}
          <div className="email-opportunity-footer"><span>From {item.email_sender}</span><div>
            {item.apply_url && <a href={item.apply_url} target="_blank" rel="noreferrer">Open application link ↗</a>}
            {!item.created_job_id && <button className="btn btn-sm btn-outline-primary" disabled={opportunityBusy === item.id} onClick={() => startEditing(item)}>Edit details</button>}
            {item.review_status !== "dismissed" && <button className="btn btn-sm btn-outline-secondary" disabled={opportunityBusy === item.id} onClick={() => updateOpportunity(item.id, "dismissed")}>Dismiss</button>}
            {!item.created_job_id && <button className="btn btn-sm btn-primary" disabled={opportunityBusy === item.id || !item.job_title || !item.company} onClick={() => addOpportunityToJobs(item.id)}>{opportunityBusy === item.id ? "Saving…" : "Add to Job Discovery"}</button>}
            {item.created_job_id && <span className="text-success small"><CheckCircle2 size={14}/> Added to Job Discovery</span>}
          </div></div>
        </article>)}</div>}
    </section>
    <p className="email-privacy-note">Privacy: message metadata, snippets and extracted opportunity details are stored locally. Full email bodies are processed in memory and not saved. CareerPilot does not send, archive or delete messages.</p>
  </div>;
}

function Applications() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function load() {
    setLoading(true); setError("");
    try {
      const result = await fetchApplications();
      setItems(result.items || []);
    } catch (err) {
      setError(err.response?.data?.detail || "Could not load application drafts.");
    } finally { setLoading(false); }
  }
  useEffect(() => { load(); }, []);

  async function decide(id, decision) {
    setBusy(id); setError(""); setNotice("");
    try {
      const result = await decideApplication(id, decision);
      setNotice(decision === "approve"
        ? "Application approved. It is ready for submission when a supported application connector is available."
        : "Application draft rejected.");
      await load();
    } catch (err) {
      setError(err.response?.data?.detail || "Could not update application approval.");
    } finally { setBusy(""); }
  }

  return <div className="job-workspace">
    <section className="job-intro"><div><span className="eyebrow light">APPLICATION AGENT</span><h2>Review applications prepared by CareerPilot.</h2><p>CareerPilot prepares a draft and selects your latest analysed resume. Nothing is submitted without your approval.</p></div><button className="btn btn-light" onClick={load}><RefreshCw size={16} className="me-2"/>Refresh</button></section>
    {notice && <div className="alert alert-success mt-3">{notice}</div>}
    {error && <div className="alert alert-warning mt-3">{error}</div>}
    <section className="panel mt-3">
      <div className="job-results-heading"><div><span className="eyebrow">YOUR APPLICATIONS</span><h3>Approval queue</h3></div><span className="result-count">{items.filter(item => item.status === "pending_approval").length} awaiting approval</span></div>
      {loading ? <p className="muted">Loading application drafts…</p> : items.length === 0 ? <div className="empty-jobs"><FileText size={28}/><strong>No application drafts yet</strong><span>Add a job from Email Intelligence or Job Discovery to prepare an application draft.</span></div> :
        <div className="job-list">{items.map(item => <article className="email-opportunity-card" key={item.id}>
          <div className="email-opportunity-header"><div><h4>{item.job_title} · {item.company}</h4><strong>{item.location || "Location not specified"}</strong><span>{item.source} · Match score {item.match_score}%</span></div><span className={"opportunity-status status-" + item.status}>{item.status.replaceAll("_", " ")}</span></div>
          <div className="mt-3"><strong>Cover letter draft</strong><pre className="resume-preview">{item.cover_letter}</pre></div>
          <div className="email-opportunity-footer"><span>{item.resume_id ? "Analysed resume selected" : "No analysed resume selected — upload one in My Profile"}</span><div>
            {item.source_url && <a href={item.source_url} target="_blank" rel="noreferrer">View job ↗</a>}
            {item.status === "pending_approval" && <><button className="btn btn-sm btn-outline-secondary" disabled={busy === item.id} onClick={() => decide(item.id, "reject")}>Reject</button><button className="btn btn-sm btn-primary" disabled={busy === item.id} onClick={() => decide(item.id, "approve")}>{busy === item.id ? "Saving…" : "Approve application"}</button></>}
            {item.status === "approved" && <span className="text-success small">Approved · Awaiting supported submission method</span>}
          </div></div>
        </article>)}</div>}
    </section>
  </div>;
}

function JobDiscovery() {
  const [jobs, setJobs] = useState([]);
  const [query, setQuery] = useState("");
  const [location, setLocation] = useState("");
  const [minScore, setMinScore] = useState("0");
  const [recommendation, setRecommendation] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({
    title: "", company: "", location: "Kolkata, India", required_skills: "",
    description: "", experience_level: "fresher", employment_type: "Full-time",
    salary_min: "", salary_max: "", salary_period: "yearly", source: "Manual", source_url: ""
  });

  async function loadJobs() {
    setLoading(true); setError("");
    try {
      const result = await fetchJobs({
        q: query || undefined, location: location || undefined,
        min_score: Number(minScore), recommendation: recommendation || undefined,
        limit: 100,
      });
      setJobs(result.items || []);
    } catch (err) {
      setError(err.response?.data?.detail || "Could not load jobs. Make sure your candidate profile exists.");
    } finally { setLoading(false); }
  }
  useEffect(() => { loadJobs(); }, []);

  function updateForm(event) {
    setForm(current => ({ ...current, [event.target.name]: event.target.value }));
  }
  async function submitJob(event) {
    event.preventDefault(); setSaving(true); setError(""); setNotice("");
    try {
      await createJob({
        ...form,
        required_skills: form.required_skills.split(/[,;]+/).map(x => x.trim()).filter(Boolean),
        salary_min: form.salary_min === "" ? null : Number(form.salary_min),
        salary_max: form.salary_max === "" ? null : Number(form.salary_max),
        source_url: form.source_url || null,
      });
      setNotice("Job saved and matched against your candidate profile.");
      setShowForm(false);
      setForm(current => ({ ...current, title: "", company: "", required_skills: "", description: "", salary_min: "", salary_max: "", source_url: "" }));
      await loadJobs();
    } catch (err) {
      setError(err.response?.data?.detail || "Could not save this job. Check the details and salary range.");
    } finally { setSaving(false); }
  }

  return <div className="job-workspace">
    <section className="job-intro"><div><span className="eyebrow light">CAREER INTELLIGENCE</span><h2>Find the roles that fit your next move.</h2><p>Add a job description and CareerPilot will score it against your profile, skills, location and salary preferences.</p></div><button className="btn btn-light" onClick={() => setShowForm(value => !value)}><BriefcaseBusiness size={16} className="me-2" />{showForm ? "Close form" : "Add a job"}</button></section>
    {notice && <div className="alert alert-success mt-3">{notice}</div>}
    {error && <div className="alert alert-warning mt-3">{error}</div>}
    {showForm && <form className="panel job-form-panel mt-3" onSubmit={submitJob}>
      <div className="panel-heading"><div><span className="eyebrow">JOB INPUT</span><h3>Add a job opportunity</h3></div><FileText size={20}/></div>
      <div className="form-grid">
        <Field label="Job title" name="title" value={form.title} onChange={updateForm} required />
        <Field label="Company" name="company" value={form.company} onChange={updateForm} required />
        <Field label="Location" name="location" value={form.location} onChange={updateForm} />
        <Field label="Required skills (comma separated)" name="required_skills" value={form.required_skills} onChange={updateForm} placeholder="Python, SQL, Power BI" />
        <Field label="Experience requirement" name="experience_level" value={form.experience_level} onChange={updateForm} />
        <Field label="Employment type" name="employment_type" value={form.employment_type} onChange={updateForm} />
        <Field label="Minimum salary" name="salary_min" type="number" value={form.salary_min} onChange={updateForm} />
        <Field label="Maximum salary" name="salary_max" type="number" value={form.salary_max} onChange={updateForm} />
        <Field label="Source (e.g. Naukri, LinkedIn)" name="source" value={form.source} onChange={updateForm} />
        <Field label="Job URL (optional)" name="source_url" value={form.source_url} onChange={updateForm} />
      </div>
      <div className="field mt-3"><label htmlFor="job-description">Job description</label><textarea id="job-description" className="form-control" rows="5" name="description" value={form.description} onChange={updateForm} placeholder="Paste the job description and responsibilities here…"/></div>
      <div className="d-flex gap-2 mt-3"><button className="btn btn-primary" disabled={saving}>{saving ? "Scoring job…" : "Save and analyse job"}</button><button type="button" className="btn btn-outline-secondary" onClick={() => setShowForm(false)}>Cancel</button></div>
      <small className="text-secondary d-block mt-2">Use job details you are authorised to access. Duplicate jobs are detected and not stored twice.</small>
    </form>}
    <div className="panel job-filter-panel mt-3">
      <div className="job-filter-grid">
        <input className="form-control" placeholder="Search title, company or skills" value={query} onChange={e => setQuery(e.target.value)} />
        <input className="form-control" placeholder="Filter location" value={location} onChange={e => setLocation(e.target.value)} />
        <select className="form-select" value={minScore} onChange={e => setMinScore(e.target.value)}><option value="0">All match scores</option><option value="50">50% and above</option><option value="75">75% and above</option><option value="90">90% and above</option></select>
        <select className="form-select" value={recommendation} onChange={e => setRecommendation(e.target.value)}><option value="">All recommendations</option><option value="apply">Apply</option><option value="review">Review</option><option value="low_match">Low match</option></select>
        <button className="btn btn-primary" onClick={loadJobs}><Search size={15} className="me-1"/>Find jobs</button>
      </div>
      <div className="job-results-heading"><div><span className="eyebrow">YOUR OPPORTUNITIES</span><h3>Job matches</h3></div><span className="result-count">{jobs.length} shown</span></div>
      {loading ? <p className="muted">Scoring opportunities…</p> : jobs.length === 0 ? <div className="empty-jobs"><BriefcaseBusiness size={30}/><strong>No jobs yet</strong><span>Add a job description to start building your personalised shortlist.</span></div> :
        <div className="job-list">{jobs.map(match => <JobMatchCard key={match.job.id} match={match}/>)}</div>}
    </div>
  </div>;
}

function JobMatchCard({ match }) {
  const job = match.job;
  const badgeClass = match.recommendation === "apply" ? "match-apply" : match.recommendation === "review" ? "match-review" : "match-low";
  return <article className="job-card">
    <div className="job-card-main"><div className="job-company-mark">{(job.company || "C").slice(0,1).toUpperCase()}</div><div className="job-title-block"><h4>{job.title}</h4><strong>{job.company}</strong><span>{job.location} · {job.employment_type || "Employment type not specified"} · {job.source}</span></div></div>
    <div className="job-score"><strong>{match.score}%</strong><span>match</span><span className={`recommendation-pill ${badgeClass}`}>{match.recommendation.replace("_"," ")}</span></div>
    <p className="job-explanation">{match.explanation}</p>
    <div className="job-skills"><div><b>Matched</b>{match.matched_skills.length ? match.matched_skills.map(skill => <span className="skill-chip" key={skill}>{skill}</span>) : <span className="muted">None identified</span>}</div><div><b>Missing</b>{match.missing_skills.length ? match.missing_skills.map(skill => <span className="missing-chip" key={skill}>{skill}</span>) : <span className="muted">No listed gaps</span>}</div></div>
    <div className="job-score-breakdown"><span>Skills <b>{match.skills_score}/40</b></span><span>Role <b>{match.role_score}/25</b></span><span>Location <b>{match.location_score}/15</b></span><span>Experience <b>{match.experience_score}/10</b></span><span>Salary <b>{match.salary_score}/10</b></span></div>
    <div className="job-card-footer"><span>{job.salary_min || job.salary_max ? `Salary: ${job.currency} ${job.salary_min ?? "—"}–${job.salary_max ?? "—"} ${job.salary_period}` : "Salary not disclosed"}</span>{job.source_url && <a href={job.source_url} target="_blank" rel="noreferrer">View original listing ↗</a>}</div>
  </article>;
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
