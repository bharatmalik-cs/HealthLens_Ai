import { useState } from "react";
import { ShieldCheck, Check, X, Loader2 } from "lucide-react";
import { api } from "../api";
import { colors } from "../theme";
import { Card, Field, TextInput, Select, Button } from "../components/ui";

export default function EligibilityPage() {
  const [age, setAge] = useState("45");
  const [category, setCategory] = useState("general");
  const [occupation, setOccupation] = useState("");
  const [kutcha, setKutcha] = useState(false);
  const [taxPayer, setTaxPayer] = useState(false);
  const [govtEmployee, setGovtEmployee] = useState(false);
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const check = async () => {
    setLoading(true);
    try {
      setResult(await api.checkPmjay({
        age: parseInt(age, 10), category, occupation: occupation || undefined,
        has_kutcha_house: kutcha, is_income_tax_payer: taxPayer, is_govt_employee: govtEmployee,
      }));
    } catch (e: any) {
      setResult({ error: e.message });
    } finally {
      setLoading(false);
    }
  };

  return (
    <Card className="max-w-2xl">
      <h1 className="font-display text-xl mb-1" style={{ color: colors.text }}>
        PM-JAY (Ayushman Bharat) eligibility pre-check
      </h1>
      <p className="text-xs mb-5" style={{ color: colors.textMuted }}>
        Based on real published SECC 2011 / occupational criteria.
      </p>

      <div className="grid md:grid-cols-2 gap-x-4">
        <Field label="Age">
          <TextInput type="number" value={age} onChange={(e) => setAge(e.target.value)} />
        </Field>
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

      <Button onClick={check} disabled={loading}>
        {loading ? <Loader2 size={14} className="animate-spin" /> : <ShieldCheck size={14} />} Check eligibility
      </Button>

      {result && !result.error && (
        <div className="mt-5 rounded-lg p-4" style={{
          background: result.eligible ? colors.accentDim : colors.dangerDim,
          border: `1px solid ${result.eligible ? colors.accent : colors.danger}44`,
        }}>
          <div className="flex items-center gap-2 mb-2">
            {result.eligible ? <Check size={16} color={colors.accent} /> : <X size={16} color={colors.danger} />}
            <span className="text-sm font-medium" style={{ color: colors.text }}>{result.eligible ? "Eligible" : "Not eligible"}</span>
          </div>
          <p className="text-sm mb-2" style={{ color: colors.text }}>{result.reason}</p>
          <p className="text-xs font-mono" style={{ color: colors.textMuted }}>{result.disclaimer}</p>
        </div>
      )}
    </Card>
  );
}
