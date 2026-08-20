const API = "http://127.0.0.1:8000/api";

async function request(path: string, options: RequestInit = {}) {
  const headers = new Headers(options.headers || {});
  if (!(options.body instanceof FormData)) headers.set("Content-Type", "application/json");
  const response = await fetch(`${API}${path}`, { ...options, headers });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail || "Não foi possível concluir a operação.");
  }
  const type = response.headers.get("content-type") || "";
  return type.includes("application/json") ? response.json() : response.blob();
}

export const api = {
  dashboard: () => request("/dashboard"),
  clients: () => request("/clients"),
  client: (id: number) => request(`/clients/${id}`),
  cases: (clientId?: number) => request(`/cases${clientId ? `?client_id=${clientId}` : ""}`),
  createCase: (clientId: number, data: any) => request(`/clients/${clientId}/cases`, { method: "POST", body: JSON.stringify(data) }),
  case: (id: number) => request(`/cases/${id}`),
  updateCase: (id: number, data: any) => request(`/cases/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  createClient: (data: any) => request("/clients", { method: "POST", body: JSON.stringify(data) }),
  deleteClient: (id: number) => request(`/clients/${id}`, { method: "DELETE" }),
  identities: (id: number) => request(`/clients/${id}/identities`),
  addIdentity: (id: number, data: any) => request(`/clients/${id}/identities`, { method: "POST", body: JSON.stringify(data) }),
  deleteIdentity: (id: number) => request(`/identities/${id}`, { method: "DELETE" }),
  findings: (params = "") => request(`/findings${params ? `?${params}` : ""}`),
  candidateReport: (clientId: number) => request(`/clients/${clientId}/candidate-report`),
  reviewCandidate: (id: number, data: any) => request(`/findings/${id}/review`, { method: "PATCH", body: JSON.stringify(data) }),
  updateFinding: (id: number, data: any) => request(`/findings/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  sources: (params: Record<string, string | number | boolean | undefined> = {}) => {
    const query = new URLSearchParams();
    Object.entries(params).forEach(([key, value]) => { if (value !== undefined && value !== "") query.set(key, String(value)); });
    const suffix = query.toString() ? `?${query.toString()}` : "";
    return request(`/sources${suffix}`);
  },
  createSource: (data: any) => request("/sources", { method: "POST", body: JSON.stringify(data) }),
  verifySource: (id: number) => request(`/sources/${id}/verify`, { method: "POST" }),
  evidence: (findingId: number) => request(`/findings/${findingId}/evidence`),
  createEvidence: (data: any) => request("/evidence", { method: "POST", body: JSON.stringify(data) }),
  verifyEvidence: (id: number) => request(`/evidence/${id}/verify`, { method: "POST" }),
  identityGraph: (clientId: number) => request(`/clients/${clientId}/identity-graph`),
  correlation: (clientId: number) => request(`/clients/${clientId}/correlation`),
  riskScore: (clientId: number) => request(`/clients/${clientId}/risk-score`),
  privacyScore: (clientId: number) => request(`/clients/${clientId}/privacy-score`),
  seedSources: () => request("/sources/seed", { method: "POST" }),
  scans: () => request("/scans"),
  createScan: (data: any) => request("/scans", { method: "POST", body: JSON.stringify(data) }),
  forensicScans: (clientId?: number) => request(`/forensic/scans${clientId ? `?client_id=${clientId}` : ""}`),
  createForensicScan: (data: any) => request("/forensic/scan", { method: "POST", body: JSON.stringify(data) }),
  forensicScan: (id: number) => request(`/forensic/scans/${id}`),
  forensicEvidence: (findingId: number) => request(`/forensic/evidence/${findingId}`),
  removals: () => request("/removals"),
  createRemoval: (data: any) => request("/removals", { method: "POST", body: JSON.stringify(data) }),
  updateRemoval: (id: number, data: any) => request(`/removals/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  logs: () => request("/logs"),
  report: (id: number) => request(`/reports/${id}`),
  license: () => request("/license"),
  createPaymentOrder: () => request("/payments/orders", { method: "POST", body: JSON.stringify({ plan: "PREMIUM" }) }),
  paymentOrder: (id: number) => request(`/payments/orders/${id}`),
  imageAssets: (clientId: number) => request(`/clients/${clientId}/image-assets`),
  uploadImage: (clientId: number, file: File, caseId?: number, corpusRole = "QUERY", sourceUrl = "", sourceTitle = "") => {
    const form = new FormData();
    form.append("file", file);
    form.append("consent_confirmed", "true");
    form.append("corpus_role", corpusRole);
    if (caseId) form.append("case_id", String(caseId));
    if (sourceUrl) form.append("source_url", sourceUrl);
    if (sourceTitle) form.append("source_title", sourceTitle);
    return request(`/clients/${clientId}/image-assets`, { method: "POST", body: form });
  },
  localImageMatches: (assetId: number, limit = 20) => request(`/image-assets/${assetId}/local-matches?limit=${limit}`),
  searchImage: (assetId: number, sourceIds: number[], confirm = false, confirmExternalBiometricTransfer = false) => request(`/image-assets/${assetId}/search`, { method: "POST", body: JSON.stringify({ source_ids: sourceIds, confirm_public_search: confirm, confirm_external_biometric_transfer: confirmExternalBiometricTransfer }) }),
  imageSearches: (assetId: number) => request(`/image-assets/${assetId}/searches`),
  imageFindings: (assetId: number) => request(`/image-assets/${assetId}/findings`),
};
