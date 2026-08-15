import { useEffect, useState } from "react";
import { useNavigate, Navigate } from "react-router-dom";
import { Plus, ChevronRight, Loader2 } from "lucide-react";
import { api } from "../api";
import { useAuth } from "../auth";
import { colors } from "../theme";
import { Card, Field, TextInput, Select, Button } from "../components/ui";

export default function PatientsListPage() {
  const { role, patientId } = useAuth();

  // A patient account only ever has one record — their own. Skip the list
  // entirely and go straight there instead of showing an admin-style list
  // that (correctly) they don't have permission to load anyway.
  if (role === "patient" && patientId) {
    return <Navigate to={`/patients/${patientId}`} replace />;
  }

  return <AdminPatientsList />;
}

function AdminPatientsList() {
  const [patients, setPatients] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const navigate = useNavigate();

  const refresh = () => {
    setLoading(true);
    api.listPatients().then(setPatients).catch(() => {}).finally(() => setLoading(false));
  };

  useEffect(refresh, []);

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="font-display text-2xl mb-1" style={{ color: colors.text }}>
            Patients
          </h1>
          <p className="text-sm" style={{ color: colors.textMuted }}>
            Upload a report to build a unified, searchable health timeline.
          </p>
        </div>
        <Button onClick={() => setShowForm((s) => !s)}>
          <Plus size={15} /> New patient
        </Button>
      </div>

      {showForm && <NewPatientForm onCreated={(id) => navigate(`/patients/${id}`)} />}

      <Card>
        {loading ? (
          <Loader2 className="animate-spin" color={colors.textMuted} />
        ) : patients.length === 0 ? (
          <p className="text-sm font-mono" style={{ color: colors.textMuted }}>
            No patients yet — create one to get started.
          </p>
        ) : (
          <div className="space-y-1.5">
            {patients.map((p) => (
              <button
                key={p.id}
                onClick={() => navigate(`/patients/${p.id}`)}
                className="w-full flex items-center justify-between text-left px-4 py-3 rounded-md hover:opacity-80 transition-opacity"
                style={{ background: colors.bg }}
              >
                <div>
                  <span style={{ color: colors.text }}>{p.name}</span>
                  <span className="font-mono text-xs ml-2" style={{ color: colors.textMuted }}>
                    {p.district || "—"} · {p.gender}
                  </span>
                </div>
                <ChevronRight size={15} color={colors.textMuted} />
              </button>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}

function NewPatientForm({ onCreated }: { onCreated: (id: string) => void }) {
  const [name, setName] = useState("");
  const [gender, setGender] = useState("male");
  const [birthDate, setBirthDate] = useState("");
  const [district, setDistrict] = useState("Meerut");
  const [village, setVillage] = useState("");
  const [emergencyName, setEmergencyName] = useState("");
  const [emergencyPhone, setEmergencyPhone] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const submit = async () => {
    if (!name || !birthDate) {
      setError("Name and birth date are required.");
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      const patient = await api.createPatient({
        name, gender, birth_date: birthDate, district, village: village || undefined,
        emergency_contact_name: emergencyName || undefined,
        emergency_contact_phone: emergencyPhone || undefined,
      });
      onCreated(patient.id);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Card>
      <h3 className="font-display text-base mb-4" style={{ color: colors.text }}>
        New patient
      </h3>
      <div className="grid md:grid-cols-2 gap-x-4">
        <Field label="Name">
          <TextInput value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g. Sunita Devi" />
        </Field>
        <Field label="Gender">
          <Select value={gender} onChange={(e) => setGender(e.target.value)}>
            <option value="male">Male</option>
            <option value="female">Female</option>
            <option value="other">Other</option>
          </Select>
        </Field>
        <Field label="Birth date">
          <TextInput type="date" value={birthDate} onChange={(e) => setBirthDate(e.target.value)} />
        </Field>
        <Field label="District">
          <Select value={district} onChange={(e) => setDistrict(e.target.value)}>
            <option value="Meerut">Meerut</option>
            <option value="Ghaziabad">Ghaziabad</option>
            <option value="Fatehpur">Fatehpur</option>
          </Select>
        </Field>
        <Field label="Village (optional)">
          <TextInput value={village} onChange={(e) => setVillage(e.target.value)} />
        </Field>
        <Field label="Emergency contact name">
          <TextInput value={emergencyName} onChange={(e) => setEmergencyName(e.target.value)} />
        </Field>
        <Field label="Emergency contact phone">
          <TextInput value={emergencyPhone} onChange={(e) => setEmergencyPhone(e.target.value)} />
        </Field>
      </div>
      <Button onClick={submit} disabled={submitting}>
        {submitting ? <Loader2 size={14} className="animate-spin" /> : <Plus size={14} />} Create patient
      </Button>
      {error && <p className="text-xs mt-3" style={{ color: colors.danger }}>{error}</p>}
    </Card>
  );
}
