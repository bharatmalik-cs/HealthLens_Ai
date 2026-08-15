import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { HeartPulse, Phone, AlertTriangle, Pill, Droplet, Loader2, Siren, MapPin } from "lucide-react";
import { api } from "../api";
import { colors } from "../theme";

export default function EmergencyCardPage() {
  const { token } = useParams<{ token: string }>();
  const [card, setCard] = useState<any>(null);
  const [error, setError] = useState(false);
  const [nearestFacility, setNearestFacility] = useState<any>(null);

  useEffect(() => {
    if (!token) return;
    api.getEmergencyCard(token).then(setCard).catch(() => setError(true));

    // Best-effort geolocation for "nearest hospital, call now" — falls back
    // silently (Meerut center) if the browser denies location access, since
    // this is a bonus convenience, not the core emergency info.
    if (navigator.geolocation) {
      navigator.geolocation.getCurrentPosition(
        (pos) => {
          api.nearestFacilities(pos.coords.latitude, pos.coords.longitude, 1)
            .then((r) => setNearestFacility(r[0]))
            .catch(() => {});
        },
        () => {
          api.nearestFacilities(28.98, 77.7, 1).then((r) => setNearestFacility(r[0])).catch(() => {});
        },
        { timeout: 5000 }
      );
    }
  }, [token]);

  return (
    <div className="min-h-screen w-full flex items-center justify-center p-6" style={{ background: colors.bg }}>
      <div className="w-full max-w-sm">
        <div className="flex items-center gap-2 justify-center mb-6">
          <div className="w-8 h-8 rounded-md flex items-center justify-center" style={{ background: colors.accent }}>
            <HeartPulse size={18} color="#08201A" strokeWidth={2.5} />
          </div>
          <span className="font-display text-xl" style={{ color: colors.text }}>HealthLens AI Emergency Card</span>
        </div>

        {error && (
          <div className="rounded-xl p-6 text-center" style={{ background: colors.surface, border: `1px solid ${colors.border}` }}>
            <p className="text-sm" style={{ color: colors.textMuted }}>Emergency card not found.</p>
          </div>
        )}

        {!card && !error && <Loader2 className="animate-spin mx-auto" color={colors.textMuted} />}

        {card && (
          <div className="rounded-xl overflow-hidden" style={{ background: colors.surface, border: `1px solid ${colors.border}` }}>
            <div className="p-5 text-center" style={{ background: colors.accentDim }}>
              <p className="font-display text-2xl" style={{ color: colors.text }}>{card.name}</p>
            </div>

            <div className="p-5 space-y-5">
              <div className="flex items-center gap-3">
                <Droplet size={20} color={colors.danger} />
                <div>
                  <p className="text-xs" style={{ color: colors.textMuted }}>Blood group</p>
                  <p className="text-lg font-display" style={{ color: colors.text }}>{card.blood_group || "Not recorded"}</p>
                </div>
              </div>

              <div className="flex items-start gap-3">
                <AlertTriangle size={20} color={colors.warn} className="mt-0.5" />
                <div>
                  <p className="text-xs" style={{ color: colors.textMuted }}>Allergies</p>
                  {card.allergies.length === 0 ? (
                    <p className="text-sm" style={{ color: colors.text }}>None recorded</p>
                  ) : (
                    card.allergies.map((a: string) => <p key={a} className="text-sm font-medium" style={{ color: colors.danger }}>{a}</p>)
                  )}
                </div>
              </div>

              <div className="flex items-start gap-3">
                <HeartPulse size={20} color={colors.accent} className="mt-0.5" />
                <div>
                  <p className="text-xs" style={{ color: colors.textMuted }}>Chronic conditions</p>
                  {card.chronic_conditions.length === 0 ? (
                    <p className="text-sm" style={{ color: colors.text }}>None recorded</p>
                  ) : (
                    card.chronic_conditions.map((c: string) => <p key={c} className="text-sm" style={{ color: colors.text }}>{c}</p>)
                  )}
                </div>
              </div>

              <div className="flex items-start gap-3">
                <Pill size={20} color={colors.accent} className="mt-0.5" />
                <div>
                  <p className="text-xs" style={{ color: colors.textMuted }}>Critical medicines</p>
                  {card.critical_medicines.length === 0 ? (
                    <p className="text-sm" style={{ color: colors.text }}>None recorded</p>
                  ) : (
                    card.critical_medicines.map((m: any) => (
                      <p key={m.label} className="text-sm" style={{ color: colors.text }}>{m.label} {m.value_text}</p>
                    ))
                  )}
                </div>
              </div>

              {card.emergency_contact_phone && (
                <a
                  href={`tel:${card.emergency_contact_phone}`}
                  className="flex items-center justify-center gap-2 w-full py-3 rounded-lg text-sm font-medium"
                  style={{ background: colors.accent, color: "#08201A" }}
                >
                  <Phone size={15} /> Call {card.emergency_contact_name || "emergency contact"}
                </a>
              )}

              <a
                href={`tel:${card.national_ambulance_number || "108"}`}
                className="flex items-center justify-center gap-2 w-full py-3 rounded-lg text-sm font-medium"
                style={{ background: colors.danger, color: "#1A0808" }}
              >
                <Siren size={15} /> Call ambulance — {card.national_ambulance_number || "108"} (free, nationwide)
              </a>

              {nearestFacility && (
                <div className="rounded-lg p-3 flex items-center justify-between gap-3" style={{ background: colors.bg, border: `1px solid ${colors.border}` }}>
                  <div className="min-w-0">
                    <p className="text-xs flex items-center gap-1" style={{ color: colors.textMuted }}>
                      <MapPin size={11} /> Nearest facility ({nearestFacility.distance_km} km)
                    </p>
                    <p className="text-sm truncate" style={{ color: colors.text }}>{nearestFacility.name}</p>
                  </div>
                  {nearestFacility.phone ? (
                    <a href={`tel:${nearestFacility.phone}`} className="shrink-0 px-3 py-1.5 rounded-md text-xs font-medium" style={{ background: colors.accent, color: "#08201A" }}>
                      Call
                    </a>
                  ) : (
                    <span className="shrink-0 text-xs font-mono" style={{ color: colors.textMuted }}>no listed number</span>
                  )}
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
