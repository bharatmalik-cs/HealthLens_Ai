import { useState } from "react";
import { MapPin, Loader2 } from "lucide-react";
import { api } from "../api";
import { colors } from "../theme";
import { Card, Field, TextInput, Button } from "../components/ui";

export default function FacilityPage() {
  const [lat, setLat] = useState("29.03");
  const [lng, setLng] = useState("77.75");
  const [results, setResults] = useState<any[] | null>(null);
  const [loading, setLoading] = useState(false);

  const search = async () => {
    setLoading(true);
    try {
      setResults(await api.nearestFacilities(parseFloat(lat), parseFloat(lng), 6));
    } finally {
      setLoading(false);
    }
  };

  return (
    <Card className="max-w-2xl">
      <h1 className="font-display text-xl mb-1" style={{ color: colors.text }}>
        Nearest government facility
      </h1>
      <p className="text-xs mb-5" style={{ color: colors.textMuted }}>
        Ranked against real government hospitals/PHCs in UP.
      </p>

      <div className="flex gap-3 mb-5 items-end">
        <Field label="Latitude"><TextInput value={lat} onChange={(e) => setLat(e.target.value)} className="w-32" /></Field>
        <Field label="Longitude"><TextInput value={lng} onChange={(e) => setLng(e.target.value)} className="w-32" /></Field>
        <Button onClick={search} disabled={loading} className="mb-4">
          {loading ? <Loader2 size={14} className="animate-spin" /> : <MapPin size={14} />} Find nearest
        </Button>
      </div>

      {results && (
        <div className="space-y-2">
          {results.map((f) => (
            <div key={f.id} className="flex items-center justify-between text-sm px-4 py-3 rounded-md" style={{ background: colors.bg }}>
              <div>
                <div style={{ color: colors.text }}>{f.name}</div>
                <div className="text-xs font-mono" style={{ color: colors.textMuted }}>{f.address}</div>
              </div>
              <div className="font-mono text-sm" style={{ color: colors.accent }}>{f.distance_km} km</div>
            </div>
          ))}
        </div>
      )}
    </Card>
  );
}
