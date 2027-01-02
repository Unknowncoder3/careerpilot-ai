import axios from "axios";

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1",
  timeout: 30000,
});

export async function fetchHealth() {
  const { data } = await api.get("/health");
  return data;
}
export async function fetchCandidateProfile() {
  const { data } = await api.get("/candidate/profile");
  return data;
}
export async function updateCandidateProfile(payload) {
  const { data } = await api.put("/candidate/profile", payload);
  return data;
}
export async function fetchCandidateSkills() {
  const { data } = await api.get("/candidate/skills");
  return data;
}
export async function uploadResume(file) {
  const body = new FormData();
  body.append("file", file);
  const { data } = await api.post("/candidate/resume", body);
  return data;
}
export async function analyzeResume(resumeId) {
  const { data } = await api.post(`/candidate/resume/${resumeId}/analyze`);
  return data;
}

export async function fetchJobs(params = {}) {
  const { data } = await api.get("/jobs", { params });
  return data;
}
export async function createJob(payload) {
  const { data } = await api.post("/jobs", payload);
  return data;
}
export async function fetchJob(jobId) {
  const { data } = await api.get(`/jobs/${jobId}`);
  return data;
}

export async function fetchGmailStatus() {
  const { data } = await api.get("/integrations/gmail/status");
  return data;
}
export async function syncGmail() {
  const { data } = await api.post("/integrations/gmail/sync");
  return data;
}
export async function fetchGmailEmails(params = {}) {
  const { data } = await api.get("/integrations/gmail/emails", { params });
  return data;
}
export async function fetchGmailEmailContent(emailId) {
  const { data } = await api.get(`/integrations/gmail/emails/${emailId}/content`);
  return data;
}
export async function disconnectGmail() {
  const { data } = await api.delete("/integrations/gmail/disconnect");
  return data;
}
export const gmailConnectUrl = `${api.defaults.baseURL}/integrations/gmail/connect`;

export async function fetchEmailOpportunities(params = {}) {
  const { data } = await api.get("/integrations/gmail/opportunities", { params });
  return data;
}
export async function reviewEmailOpportunity(opportunityId, status) {
  const { data } = await api.patch(`/integrations/gmail/opportunities/${opportunityId}/review`, { status });
  return data;
}
export async function convertEmailOpportunity(opportunityId) {
  const { data } = await api.post(`/integrations/gmail/opportunities/${opportunityId}/convert`);
  return data;
}

export async function updateEmailOpportunity(opportunityId, payload) {
  const { data } = await api.patch(`/integrations/gmail/opportunities/${opportunityId}`, payload);
  return data;
}

export async function fetchApplications(params = {}) {
  const { data } = await api.get("/applications", { params });
  return data;
}
export async function decideApplication(applicationId, decision, note = "") {
  const { data } = await api.patch(`/applications/${applicationId}/decision`, { decision, note });
  return data;
}
