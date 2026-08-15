import { useEffect, useState } from "react";
import { AlertTriangle, Activity } from "lucide-react";
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from "recharts";
import { api } from "../api";
import { colors } from "../theme";
import { Card, Select, Badge } from "../components/ui";

export default function PopulationDashboardPage() {
  const [districts, setDistricts] = useState<string[]>([]);
  const [district, setDistrict] = useState<string>("");
  const [summary, setSummary] = useState<any>(null);
  const [alerts, setAlerts] = useState<any[]>([]);
  const [trend, setTrend] = useState<any[]>([]);
  const [trendLabel, setTrendLabel] = useState<string>("");

  useEffect(() => {
    api.listDistricts().then((d) => {
      const sorted = [...d.districts].sort((a, b) => (a === "Meerut" ? -1 : b === "Meerut" ? 1 : 0));
      setDistricts(sorted);
      if (sorted.length) setDistrict(sorted[0]);
    });
  }, []);

  useEffect(() => {
    if (!district) return;
    api.getDistrictSummary(district).then((s) => {
      setSummary(s);
      if (s.diagnoses.length) setTrendLabel(s.diagnoses[0].label);
    });
    api.getDistrictAlerts(district).then((a) => setAlerts(a.alerts));
  }, [district]);

  useEffect(() => {
    if (!district || !trendLabel) return;
    api.getDistrictTrend(district, trendLabel).then((t) => setTrend(t.trend));
  }, [district, trendLabel]);

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="font-display text-2xl mb-1" style={{ color: colors.text }}>
            Population Health Intelligence
          </h1>
          <p className="text-sm" style={{ color: colors.textMuted }}>
            Anonymized, aggregated trends across all patients — no individual identity ever surfaced here.
          </p>
        </div>
        <Select value={district} onChange={(e) => setDistrict(e.target.value)} className="w-48">
          {districts.map((d) => (
            <option key={d} value={d}>{d}</option>
          ))}
        </Select>
      </div>

      {alerts.length > 0 && (
        <div className="space-y-2">
          {alerts.map((a) => (
            <div
              key={a.label}
              className="rounded-lg p-4 flex items-start gap-3"
              style={{ background: colors.warnDim, border: `1px solid ${colors.warn}44` }}
            >
              <AlertTriangle size={18} color={colors.warn} className="shrink-0 mt-0.5" />
              <div>
                <p className="text-sm font-medium" style={{ color: colors.text }}>
                  Unusual spike detected: {a.label}
                </p>
                <p className="text-xs" style={{ color: colors.textMuted }}>
                  {a.this_month_count} cases this month
                  {a.pct_above_baseline != null && ` — ${a.pct_above_baseline}% above the trailing 3-month average (${a.trailing_avg})`}
                  {a.pct_above_baseline == null && " — no prior baseline, newly emerging signal"}
                  {" "}in {district}.
                </p>
              </div>
            </div>
          ))}
        </div>
      )}

      {summary && (
        <div className="grid md:grid-cols-4 gap-3">
          {summary.diagnoses.slice(0, 3).map((d: any) => (
            <button
              key={d.label}
              onClick={() => setTrendLabel(d.label)}
              className="text-left rounded-lg p-4 transition-opacity hover:opacity-90"
              style={{
                background: colors.surface,
                border: trendLabel === d.label ? `1px solid ${colors.accent}` : `1px solid ${colors.border}`,
              }}
            >
              <p className="text-xs" style={{ color: colors.textMuted }}>{d.label}</p>
              <p className="text-2xl font-display mt-1" style={{ color: colors.text }}>{d.current_count}</p>
              {d.pct_change != null && (
                <p className="text-xs mt-1" style={{ color: d.pct_change > 0 ? colors.warn : colors.accent }}>
                  {d.pct_change > 0 ? "↑" : "↓"} {Math.abs(d.pct_change)}% vs last quarter
                </p>
              )}
            </button>
          ))}
          <div className="rounded-lg p-4" style={{ background: colors.surface, border: `1px solid ${colors.border}` }}>
            <p className="text-xs" style={{ color: colors.textMuted }}>Records contributing</p>
            <p className="text-2xl font-display mt-1" style={{ color: colors.text }}>{summary.total_records_contributing}</p>
            <p className="text-xs mt-1" style={{ color: colors.textMuted }}>across {summary.facilities_in_district} facilities</p>
          </div>
        </div>
      )}

      {trendLabel && (
        <Card>
          <div className="flex items-center gap-2 mb-4">
            <Activity size={15} color={colors.accent} />
            <h3 className="font-display text-base" style={{ color: colors.text }}>{trendLabel} — monthly cases</h3>
          </div>
          <ResponsiveContainer width="100%" height={260}>
            <LineChart data={trend}>
              <CartesianGrid stroke={colors.border} strokeDasharray="3 3" />
              <XAxis dataKey="month" tick={{ fill: colors.textMuted, fontSize: 11 }} />
              <YAxis tick={{ fill: colors.textMuted, fontSize: 11 }} />
              <Tooltip contentStyle={{ background: colors.surface2, border: `1px solid ${colors.border}`, fontSize: 12 }} />
              <Line type="monotone" dataKey="case_count" stroke={colors.warn} strokeWidth={2.5} dot={{ r: 4 }} />
            </LineChart>
          </ResponsiveContainer>
        </Card>
      )}

      <Card>
        <p className="text-xs font-mono" style={{ color: colors.textMuted }}>
          <Badge tone="neutral">Demo data</Badge>{" "}
          This dashboard runs on synthetic seeded records for demonstration. In production, it would be powered
          entirely by real uploaded/hospital-pushed documents, aggregated the same way — no schema change needed.
        </p>
      </Card>
    </div>
  );
}
