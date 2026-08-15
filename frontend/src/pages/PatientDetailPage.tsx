import { useEffect, useState, useCallback } from "react";
import { useParams } from "react-router-dom";
import {
  Upload, Search, TrendingUp, FileText, QrCode, Loader2, AlertTriangle, Send, ShieldCheck, Check,
} from "lucide-react";
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from "recharts";
import { api } from "../api";
import { colors } from "../theme";
import { Card, Field, TextInput, Select, Button, Badge } from "../components/ui";

type Tab = "upload" | "timeline" | "search" | "trends" | "summary" | "emergency" | "scheme";

const TABS: { id: Tab; label: string; icon: React.ReactNode }[] = [
  { id: "upload", label: "Upload", icon: <Upload size={14} /> },
  { id: "timeline", label: "Timeline", icon: <FileText size={14} /> },
  { id: "search", label: "AI Search", icon: <Search size={14} /> },
  { id: "trends", label: "Trends", icon: <TrendingUp size={14} /> },
  { id: "summary", label: "Doctor Summary", icon: <FileText size={14} /> },
  { id: "scheme", label: "PM-JAY Application", icon: <ShieldCheck size={14} /> },
  { id: "emergency", label: "Emergency QR", icon: <QrCode size={14} /> },
];

export default function PatientDetailPage() {
  const { id } = useParams<{ id: string }>();
  const [tab, setTab] = useState<Tab>("upload");
  const [patient, setPatient] = useState<any>(null);

  const refreshPatient = useCallback(() => {
    if (id) api.getPatientTimeline(id).then((d) => setPatient(d.patient)).catch(() => {});
  }, [id]);

  useEffect(refreshPatient, [refreshPatient]);

  if (!id) return null;

  return (
    <div className="space-y-5">
      <div>
        <h1 className="font-display text-2xl mb-1" style={{ color: colors.text }}>
          {patient?.name || "Loading…"}
        </h1>
        {patient && (
          <p className="text-sm font-mono" style={{ color: colors.textMuted }}>
            {patient.gender} · {patient.district || "—"} · Blood group: {patient.blood_group || "unknown"}
          </p>
        )}
      </div>

      <nav className="flex flex-wrap gap-2">
        {TABS.map((t) => (
          <button
            key={t.id}
            onClick={() => setTab(t.id)}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-sm font-medium transition-colors"
            style={{
              background: tab === t.id ? colors.accent : colors.surface,
              color: tab === t.id ? "#08201A" : colors.textMuted,
              border: tab === t.id ? "none" : `1px solid ${colors.border}`,
            }}
          >
            {t.icon}
            {t.label}
          </button>
        ))}
      </nav>

      {tab === "upload" && <UploadTab patientId={id} onUploaded={refreshPatient} />}
      {tab === "timeline" && <TimelineTab patientId={id} />}
      {tab === "search" && <SearchTab patientId={id} />}
      {tab === "trends" && <TrendsTab patientId={id} />}
      {tab === "summary" && <SummaryTab patientId={id} />}
      {tab === "scheme" && <SchemeApplicationTab patientId={id} />}
      {tab === "emergency" && <EmergencyTab patientId={id} />}
    </div>
  );
}

// ---- Upload tab ----
function UploadTab({ patientId, onUploaded }: { patientId: string; onUploaded: () => void }) {
  const [file, setFile] = useState<File | null>(null);
  const [docType, setDocType] = useState("prescription");
  const [source, setSource] = useState("user_upload");
  const [uploading, setUploading] = useState(false);
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  const upload = async () => {
    if (!file) return;
    setUploading(true);
    setError(null);
    setResult(null);
    try {
      const res = await api.uploadDocument(patientId, file, docType, source);
      setResult(res);
      onUploaded();
    } catch (e: any) {
      setError(e.message);
    } finally {
      setUploading(false);
    }
  };

  return (
    <Card>
      <h3 className="font-display text-base mb-1" style={{ color: colors.text }}>
        Upload a report
      </h3>
      <p className="text-xs mb-5" style={{ color: colors.textMuted }}>
        PDF, JPG, or PNG. Runs through real OCR (Tesseract) then structured medical entity extraction.
      </p>

      <div className="grid md:grid-cols-2 gap-x-4">
        <Field label="File">
          <input
            type="file"
            accept="image/jpeg,image/png,application/pdf"
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            className="w-full text-sm"
            style={{ color: colors.text }}
          />
        </Field>
        <Field label="Document type">
          <Select value={docType} onChange={(e) => setDocType(e.target.value)}>
            <option value="prescription">Prescription</option>
            <option value="lab_report">Lab report</option>
            <option value="discharge_summary">Discharge summary</option>
            <option value="vaccination_record">Vaccination record</option>
            <option value="other">Other</option>
          </Select>
        </Field>
        <Field label="Uploaded by">
          <Select value={source} onChange={(e) => setSource(e.target.value)}>
            <option value="user_upload">Patient / family upload</option>
            <option value="hospital_upload">Hospital / doctor upload</option>
          </Select>
        </Field>
      </div>

      <Button onClick={upload} disabled={!file || uploading}>
        {uploading ? <Loader2 size={14} className="animate-spin" /> : <Upload size={14} />}
        {uploading ? "Processing (OCR + extraction)…" : "Upload & process"}
      </Button>

      {error && <p className="text-xs mt-4" style={{ color: colors.danger }}>{error}</p>}

      {result && (
        <div className="mt-5 rounded-lg p-4" style={{ background: colors.bg, border: `1px solid ${colors.border}` }}>
          <div className="flex items-center gap-2 mb-2">
            <Badge tone="good">OCR confidence: {result.ocr_confidence}%</Badge>
            <Badge tone="neutral">{result.extraction_count} records extracted</Badge>
          </div>
          <p className="text-xs font-mono mb-3" style={{ color: colors.textMuted }}>
            {result.raw_text_preview}…
          </p>
          <div className="space-y-1">
            {result.extracted_records.map((r: any) => (
              <div key={r.id} className="text-sm flex items-center gap-2" style={{ color: colors.text }}>
                <Badge tone="neutral">{r.record_type}</Badge> {r.label}
              </div>
            ))}
          </div>
        </div>
      )}
    </Card>
  );
}

// ---- Timeline tab ----
function TimelineTab({ patientId }: { patientId: string }) {
  const [data, setData] = useState<any>(null);
  useEffect(() => {
    api.getPatientTimeline(patientId).then(setData).catch(() => {});
  }, [patientId]);

  if (!data) return <Loader2 className="animate-spin" color={colors.textMuted} />;

  return (
    <div className="space-y-4">
      {data.documents.length === 0 && (
        <Card>
          <p className="text-sm font-mono" style={{ color: colors.textMuted }}>
            No documents uploaded yet.
          </p>
        </Card>
      )}
      {data.documents.map((doc: any) => (
        <Card key={doc.id}>
          <div className="flex items-center justify-between mb-3">
            <div>
              <span className="text-sm font-medium" style={{ color: colors.text }}>{doc.filename}</span>
              <span className="font-mono text-xs ml-2" style={{ color: colors.textMuted }}>
                {doc.document_type} · {new Date(doc.uploaded_at).toLocaleDateString()}
              </span>
            </div>
            <Badge tone={doc.source === "hospital_upload" ? "good" : "neutral"}>{doc.source.replace("_", " ")}</Badge>
          </div>
          <div className="space-y-1.5">
            {doc.records.map((r: any) => (
              <div key={r.id} className="flex items-center gap-2 text-sm" style={{ color: colors.text }}>
                <Badge tone="neutral">{r.record_type}</Badge>
                <span>{r.label}</span>
                {r.value_text && <span className="font-mono text-xs" style={{ color: colors.accent }}>{r.value_text}</span>}
                {r.value_numeric != null && (
                  <span className="font-mono text-xs" style={{ color: colors.accent }}>
                    {r.value_numeric} {r.unit}
                  </span>
                )}
                <span className="font-mono text-xs ml-auto" style={{ color: colors.textMuted }}>{r.recorded_date}</span>
              </div>
            ))}
          </div>
        </Card>
      ))}
    </div>
  );
}

// ---- Search tab ----
function SearchTab({ patientId }: { patientId: string }) {
  const [q, setQ] = useState("");
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const examples = [
    "Show all medicines",
    "Show abnormal reports",
    "Show diagnoses from the last 2 years",
    "Which lab tests do I have",
  ];

  const search = async (query: string) => {
    setLoading(true);
    try {
      setResult(await api.searchRecords(patientId, query));
    } catch (e) {
      setResult(null);
    } finally {
      setLoading(false);
    }
  };

  return (
    <Card>
      <h3 className="font-display text-base mb-1" style={{ color: colors.text }}>
        Ask about this patient's records
      </h3>
      <p className="text-xs mb-4" style={{ color: colors.textMuted }}>
        Searches the structured data, not just document text — dates and values included.
      </p>

      <div className="flex gap-2 mb-3">
        <TextInput value={q} onChange={(e) => setQ(e.target.value)} placeholder="e.g. show abnormal reports from the last 3 years" />
        <Button onClick={() => search(q)} disabled={!q || loading}>
          {loading ? <Loader2 size={14} className="animate-spin" /> : <Send size={14} />}
        </Button>
      </div>

      <div className="flex flex-wrap gap-2 mb-5">
        {examples.map((ex) => (
          <button
            key={ex}
            onClick={() => { setQ(ex); search(ex); }}
            className="text-xs font-mono px-2.5 py-1 rounded-full hover:opacity-80"
            style={{ background: colors.surface2, color: colors.textMuted }}
          >
            {ex}
          </button>
        ))}
      </div>

      {result && (
        <div>
          <p className="text-xs font-mono mb-3" style={{ color: colors.textMuted }}>
            {result.results.length} result(s)
          </p>
          <div className="space-y-1.5">
            {result.results.map((r: any) => (
              <div key={r.id} className="flex items-center gap-2 text-sm px-3 py-2 rounded-md" style={{ background: colors.bg, color: colors.text }}>
                <Badge tone="neutral">{r.record_type}</Badge>
                <span>{r.label}</span>
                {r.value_text && <span className="font-mono text-xs" style={{ color: colors.accent }}>{r.value_text}</span>}
                {r.value_numeric != null && <span className="font-mono text-xs" style={{ color: colors.accent }}>{r.value_numeric} {r.unit}</span>}
                <span className="font-mono text-xs ml-auto" style={{ color: colors.textMuted }}>{r.recorded_date}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </Card>
  );
}

// ---- Trends tab ----
function TrendsTab({ patientId }: { patientId: string }) {
  const [trends, setTrends] = useState<Record<string, any[]> | null>(null);

  useEffect(() => {
    api.getTrends(patientId).then((d) => setTrends(d.trends)).catch(() => {});
  }, [patientId]);

  if (!trends) return <Loader2 className="animate-spin" color={colors.textMuted} />;

  const numericLabels = Object.keys(trends).filter((label) => trends[label].some((p) => p.value_numeric != null));

  if (numericLabels.length === 0) {
    return (
      <Card>
        <p className="text-sm font-mono" style={{ color: colors.textMuted }}>
          No numeric lab values yet — upload a lab report to see trend charts.
        </p>
      </Card>
    );
  }

  return (
    <div className="space-y-5">
      {numericLabels.map((label) => {
        const points = trends[label].filter((p) => p.value_numeric != null);
        const hasAbnormal = points.some((p) => p.abnormal);
        return (
          <Card key={label}>
            <div className="flex items-center justify-between mb-3">
              <h3 className="font-display text-base" style={{ color: colors.text }}>{label}</h3>
              {hasAbnormal && <Badge tone="danger"><AlertTriangle size={11} className="inline mr-1" />abnormal reading present</Badge>}
            </div>
            <ResponsiveContainer width="100%" height={200}>
              <LineChart data={points}>
                <CartesianGrid stroke={colors.border} strokeDasharray="3 3" />
                <XAxis dataKey="recorded_date" tick={{ fill: colors.textMuted, fontSize: 11 }} />
                <YAxis tick={{ fill: colors.textMuted, fontSize: 11 }} />
                <Tooltip contentStyle={{ background: colors.surface2, border: `1px solid ${colors.border}`, fontSize: 12 }} />
                <Line type="monotone" dataKey="value_numeric" stroke={colors.accent} strokeWidth={2} dot={{ r: 3 }} />
              </LineChart>
            </ResponsiveContainer>
          </Card>
        );
      })}
    </div>
  );
}

// ---- Doctor summary tab ----
function SummaryTab({ patientId }: { patientId: string }) {
  const [summary, setSummary] = useState<any>(null);

  useEffect(() => {
    api.getDoctorSummary(patientId).then(setSummary).catch(() => {});
  }, [patientId]);

  if (!summary) return <Loader2 className="animate-spin" color={colors.textMuted} />;

  return (
    <Card>
      <h3 className="font-display text-base mb-1" style={{ color: colors.text }}>Pre-appointment summary</h3>
      <p className="text-sm mb-5" style={{ color: colors.accent }}>{summary.summary}</p>

      <div className="grid md:grid-cols-2 gap-5">
        <div>
          <p className="text-xs font-mono mb-2" style={{ color: colors.textMuted }}>Diagnoses</p>
          {summary.diagnoses.length === 0 ? <p className="text-sm" style={{ color: colors.textMuted }}>None on record</p> :
            summary.diagnoses.map((d: any) => (
              <div key={d.label} className="text-sm mb-1" style={{ color: colors.text }}>{d.label} <span className="font-mono text-xs" style={{ color: colors.textMuted }}>({d.icd10_code})</span></div>
            ))}
        </div>
        <div>
          <p className="text-xs font-mono mb-2" style={{ color: colors.textMuted }}>Allergies</p>
          {summary.allergies.length === 0 ? <p className="text-sm" style={{ color: colors.textMuted }}>None on record</p> :
            summary.allergies.map((a: string) => <div key={a} className="text-sm mb-1" style={{ color: colors.danger }}>{a}</div>)}
        </div>
        <div>
          <p className="text-xs font-mono mb-2" style={{ color: colors.textMuted }}>Current medications</p>
          {summary.current_medications.length === 0 ? <p className="text-sm" style={{ color: colors.textMuted }}>None on record</p> :
            summary.current_medications.map((m: any) => (
              <div key={m.label} className="text-sm mb-1" style={{ color: colors.text }}>{m.label} {m.value_text}</div>
            ))}
        </div>
        <div>
          <p className="text-xs font-mono mb-2" style={{ color: colors.textMuted }}>Recent labs</p>
          {summary.recent_labs.length === 0 ? <p className="text-sm" style={{ color: colors.textMuted }}>None on record</p> :
            summary.recent_labs.map((l: any, i: number) => (
              <div key={i} className="text-sm mb-1" style={{ color: colors.text }}>{l.label}: {l.value_text ?? l.value_numeric} {l.unit}</div>
            ))}
        </div>
      </div>
    </Card>
  );
}

// ---- Scheme application tab (PM-JAY prepare & confirm agent) ----
function SchemeApplicationTab({ patientId }: { patientId: string }) {
  const [category, setCategory] = useState("general");
  const [occupation, setOccupation] = useState("");
  const [kutcha, setKutcha] = useState(false);
  const [taxPayer, setTaxPayer] = useState(false);
  const [govtEmployee, setGovtEmployee] = useState(false);
  const [applications, setApplications] = useState<any[]>([]);
  const [prepared, setPrepared] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const refresh = () => {
    api.listSchemeApplications(patientId).then(setApplications).catch(() => {});
  };
  useEffect(refresh, [patientId]);

  const saveSocioeconomicAndPrepare = async () => {
    setLoading(true);
    setError(null);
    try {
      await api.updateSocioeconomic(patientId, {
        category, occupation: occupation || undefined, has_kutcha_house: kutcha,
        is_income_tax_payer: taxPayer, is_govt_employee: govtEmployee,
      });
      const result = await api.prepareSchemeApplication(patientId);
      setPrepared(result);
      if (result.eligible) refresh();
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const confirm = async (applicationId: string) => {
    await api.confirmSchemeApplication(patientId, applicationId);
    refresh();
  };
  const markSubmitted = async (applicationId: string) => {
    await api.markSchemeApplicationSubmitted(patientId, applicationId);
    refresh();
  };

  return (
    <div className="space-y-5">
      <Card>
        <h3 className="font-display text-base mb-1" style={{ color: colors.text }}>PM-JAY application agent</h3>
        <p className="text-xs mb-5" style={{ color: colors.textMuted }}>
          Fills a real PM-JAY application from this patient's data. Does not submit to the government —
          no official API access exists — but prepares a review-ready package.
        </p>

        <div className="grid md:grid-cols-2 gap-x-4">
          <Field label="Category">
            <Select value={category} onChange={(e) => setCategory(e.target.value)}>
              <option value="general">General</option>
              <option value="OBC">OBC</option>
              <option value="SC">SC</option>
              <option value="ST">ST</option>
            </Select>
          </Field>
          <Field label="Occupation (if urban worker)">
            <TextInput value={occupation} onChange={(e) => setOccupation(e.target.value)} placeholder="e.g. construction-worker" />
          </Field>
        </div>
        <div className="flex flex-wrap gap-4 mb-5 text-xs" style={{ color: colors.text }}>
          <label className="flex items-center gap-1.5"><input type="checkbox" checked={kutcha} onChange={(e) => setKutcha(e.target.checked)} /> Kutcha house</label>
          <label className="flex items-center gap-1.5"><input type="checkbox" checked={taxPayer} onChange={(e) => setTaxPayer(e.target.checked)} /> Income tax payer</label>
          <label className="flex items-center gap-1.5"><input type="checkbox" checked={govtEmployee} onChange={(e) => setGovtEmployee(e.target.checked)} /> Govt employee</label>
        </div>

        <Button onClick={saveSocioeconomicAndPrepare} disabled={loading}>
          {loading ? <Loader2 size={14} className="animate-spin" /> : <ShieldCheck size={14} />} Check & prepare application
        </Button>

        {error && <p className="text-xs mt-4" style={{ color: colors.danger }}>{error}</p>}

        {prepared && !prepared.eligible && (
          <div className="mt-5 rounded-lg p-4" style={{ background: colors.dangerDim, border: `1px solid ${colors.danger}44` }}>
            <p className="text-sm" style={{ color: colors.text }}>{prepared.reason}</p>
            <p className="text-xs font-mono mt-1" style={{ color: colors.textMuted }}>{prepared.disclaimer}</p>
          </div>
        )}
      </Card>

      {applications.length > 0 && (
        <Card>
          <h3 className="font-display text-base mb-4" style={{ color: colors.text }}>Applications</h3>
          <div className="space-y-3">
            {applications.map((a) => (
              <div key={a.id} className="rounded-lg p-4" style={{ background: colors.bg, border: `1px solid ${colors.border}` }}>
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm font-medium" style={{ color: colors.text }}>PM-JAY application</span>
                  <Badge tone={a.status === "marked_submitted_by_user" ? "good" : "neutral"}>{a.status.replace(/_/g, " ")}</Badge>
                </div>
                <p className="text-xs mb-3" style={{ color: colors.textMuted }}>{a.eligibility_reason}</p>
                <div className="font-mono text-xs space-y-1 mb-3" style={{ color: colors.text }}>
                  <div>Applicant: {a.application_snapshot.applicant_name}, age {a.application_snapshot.age}</div>
                  <div>District: {a.application_snapshot.district || "—"}</div>
                  <div>Matched rule: {a.application_snapshot.matched_rule}</div>
                </div>
                <div className="flex gap-2">
                  {a.status === "prepared" && (
                    <Button onClick={() => confirm(a.id)}><Check size={13} /> Confirm ready</Button>
                  )}
                  {a.status === "confirmed_ready_for_submission" && (
                    <Button variant="secondary" onClick={() => markSubmitted(a.id)}>Mark as submitted to pmjay.gov.in</Button>
                  )}
                </div>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}

// ---- Emergency QR tab ----
function EmergencyTab({ patientId }: { patientId: string }) {
  const [qr, setQr] = useState<{ url: string; qr_image: string } | null>(null);

  useEffect(() => {
    const baseUrl = `${window.location.origin}${window.location.pathname}#`;
    api.getEmergencyQr(patientId, baseUrl).then(setQr).catch(() => {});
  }, [patientId]);

  if (!qr) return <Loader2 className="animate-spin" color={colors.textMuted} />;

  return (
    <Card className="text-center">
      <h3 className="font-display text-base mb-1" style={{ color: colors.text }}>Emergency QR card</h3>
      <p className="text-xs mb-5 max-w-md mx-auto" style={{ color: colors.textMuted }}>
        Opens instantly with no login. Shows only blood group, allergies, critical medicines, chronic conditions,
        and emergency contact — not the full medical history.
      </p>
      <img src={qr.qr_image} alt="Emergency QR code" className="mx-auto rounded-lg" style={{ background: "white", padding: 12 }} />
      <p className="font-mono text-xs mt-4 break-all" style={{ color: colors.textMuted }}>{qr.url}</p>
    </Card>
  );
}
