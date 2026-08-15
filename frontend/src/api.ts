const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

function getToken(): string | null {
  try {
    const raw = localStorage.getItem("healthlens_auth");
    if (!raw) return null;
    return JSON.parse(raw).token ?? null;
  } catch {
    return null;
  }
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = { ...(options?.headers as any) };
  if (token) headers["Authorization"] = `Bearer ${token}`;

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      message = body.detail || message;
    } catch {
      /* ignore parse failure */
    }
    throw new Error(message);
  }
  return res.json() as Promise<T>;
}

function jsonBody(data: unknown): RequestInit {
  return { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) };
}

export const api = {
  health: () => request<{ status: string }>("/health"),

  // Auth
  signupPatient: (data: any) => request<any>("/api/auth/signup/patient", jsonBody(data)),
  signupAdmin: (data: any) => request<any>("/api/auth/signup/admin", jsonBody(data)),
  login: (email: string, password: string) => request<any>("/api/auth/login", jsonBody({ email, password })),
  me: () => request<any>("/api/auth/me"),

  // Admin
  listPendingAdmins: () => request<any[]>("/api/admin/pending-approvals"),
  listApprovedAdmins: () => request<any[]>("/api/admin/list-approved"),
  approveAdmin: (userId: string) => request<any>(`/api/admin/approve/${userId}`, { method: "POST" }),

  // Patients
  listPatients: () => request<any[]>("/api/patients"),
  createPatient: (data: any) => request<any>("/api/patients", jsonBody(data)),
  updateSocioeconomic: (patientId: string, data: any) =>
    request<any>(`/api/patients/${patientId}/socioeconomic`, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) }),
  getPatientTimeline: (id: string) => request<any>(`/api/patients/${id}`),
  getDoctorSummary: (id: string) => request<any>(`/api/patients/${id}/summary`),
  getEmergencyQr: (id: string, baseUrl: string) =>
    request<any>(`/api/patients/${id}/emergency-qr?base_url=${encodeURIComponent(baseUrl)}`),

  // Scheme applications
  prepareSchemeApplication: (patientId: string) =>
    request<any>(`/api/patients/${patientId}/scheme-applications/pmjay/prepare`, { method: "POST" }),
  confirmSchemeApplication: (patientId: string, applicationId: string) =>
    request<any>(`/api/patients/${patientId}/scheme-applications/${applicationId}/confirm`, { method: "POST" }),
  markSchemeApplicationSubmitted: (patientId: string, applicationId: string) =>
    request<any>(`/api/patients/${patientId}/scheme-applications/${applicationId}/mark-submitted`, { method: "POST" }),
  listSchemeApplications: (patientId: string) =>
    request<any[]>(`/api/patients/${patientId}/scheme-applications`),

  // Documents
  uploadDocument: (patientId: string, file: File, documentType: string, source: string) => {
    const form = new FormData();
    form.append("file", file);
    form.append("document_type", documentType);
    form.append("source", source);
    return request<any>(`/api/patients/${patientId}/documents`, { method: "POST", body: form });
  },

  // Search / trends
  searchRecords: (patientId: string, q: string) =>
    request<any>(`/api/patients/${patientId}/search?q=${encodeURIComponent(q)}`),
  getTrends: (patientId: string) => request<any>(`/api/patients/${patientId}/trends`),

  // Emergency (public)
  getEmergencyCard: (token: string) => request<any>(`/api/emergency/${token}`),

  // Eligibility
  checkPmjay: (profile: any) => request<any>("/api/eligibility/pmjay", jsonBody(profile)),

  // Facilities
  nearestFacilities: (lat: number, lng: number, limit = 5) =>
    request<any[]>(`/api/facilities/nearest?lat=${lat}&lng=${lng}&limit=${limit}`),

  // Population dashboard
  listDistricts: () => request<{ districts: string[] }>("/api/population/districts"),
  getDistrictSummary: (district: string) => request<any>(`/api/population/${district}/summary`),
  getDistrictTrend: (district: string, label: string, months = 6) =>
    request<any>(`/api/population/${district}/trend?label=${encodeURIComponent(label)}&months=${months}`),
  getDistrictAlerts: (district: string) => request<any>(`/api/population/${district}/alerts`),
};
