import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { HeartPulse, Loader2 } from "lucide-react";
import { useAuth } from "../auth";
import { colors } from "../theme";
import { Card, Field, TextInput, Select, Button } from "../components/ui";

type Mode = "login" | "signup-patient" | "signup-admin";

export default function LoginPage() {
  const [mode, setMode] = useState<Mode>("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");
  const [gender, setGender] = useState("male");
  const [birthDate, setBirthDate] = useState("");
  const [district, setDistrict] = useState("Meerut");
  const [hospitalName, setHospitalName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const { loginPatient, signupPatient, signupAdmin } = useAuth();
  const navigate = useNavigate();

  const submit = async () => {
    setError(null);
    setLoading(true);
    try {
      if (mode === "login") {
        await loginPatient(email, password);
      } else if (mode === "signup-patient") {
        await signupPatient({ email, password, name, gender, birth_date: birthDate, district });
      } else {
        await signupAdmin({ email, password, hospital_name: hospitalName });
      }
      navigate("/");
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen w-full flex items-center justify-center p-6" style={{ background: colors.bg }}>
      <div className="w-full max-w-sm">
        <div className="flex items-center gap-2 justify-center mb-6">
          <div className="w-8 h-8 rounded-md flex items-center justify-center" style={{ background: colors.accent }}>
            <HeartPulse size={18} color="#08201A" strokeWidth={2.5} />
          </div>
          <span className="font-display text-xl" style={{ color: colors.text }}>
            HealthLens <span style={{ color: colors.accent }}>AI</span>
          </span>
        </div>

        <Card>
          <div className="flex gap-2 mb-5 text-xs font-mono">
            <button onClick={() => setMode("login")} className="flex-1 py-1.5 rounded-md" style={{ background: mode === "login" ? colors.accent : colors.surface2, color: mode === "login" ? "#08201A" : colors.textMuted }}>Login</button>
            <button onClick={() => setMode("signup-patient")} className="flex-1 py-1.5 rounded-md" style={{ background: mode === "signup-patient" ? colors.accent : colors.surface2, color: mode === "signup-patient" ? "#08201A" : colors.textMuted }}>Patient signup</button>
            <button onClick={() => setMode("signup-admin")} className="flex-1 py-1.5 rounded-md" style={{ background: mode === "signup-admin" ? colors.accent : colors.surface2, color: mode === "signup-admin" ? "#08201A" : colors.textMuted }}>Hospital signup</button>
          </div>

          <Field label="Email">
            <TextInput type="email" value={email} onChange={(e) => setEmail(e.target.value)} />
          </Field>
          <Field label="Password">
            <TextInput type="password" value={password} onChange={(e) => setPassword(e.target.value)} />
          </Field>

          {mode === "signup-patient" && (
            <>
              <Field label="Name"><TextInput value={name} onChange={(e) => setName(e.target.value)} /></Field>
              <Field label="Gender">
                <Select value={gender} onChange={(e) => setGender(e.target.value)}>
                  <option value="male">Male</option>
                  <option value="female">Female</option>
                  <option value="other">Other</option>
                </Select>
              </Field>
              <Field label="Birth date"><TextInput type="date" value={birthDate} onChange={(e) => setBirthDate(e.target.value)} /></Field>
              <Field label="District">
                <Select value={district} onChange={(e) => setDistrict(e.target.value)}>
                  <option value="Meerut">Meerut</option>
                  <option value="Ghaziabad">Ghaziabad</option>
                  <option value="Fatehpur">Fatehpur</option>
                </Select>
              </Field>
            </>
          )}

          {mode === "signup-admin" && (
            <Field label="Hospital / clinic name">
              <TextInput value={hospitalName} onChange={(e) => setHospitalName(e.target.value)} />
            </Field>
          )}

          {mode === "signup-admin" && (
            <p className="text-xs font-mono mb-4" style={{ color: colors.textMuted }}>
              New hospital accounts need approval from an existing approved admin before they can upload documents on a patient's behalf.
            </p>
          )}

          <Button onClick={submit} disabled={loading} className="w-full justify-center">
            {loading ? <Loader2 size={14} className="animate-spin" /> : null}
            {mode === "login" ? "Log in" : "Create account"}
          </Button>

          {error && <p className="text-xs mt-3" style={{ color: colors.danger }}>{error}</p>}
        </Card>
      </div>
    </div>
  );
}
