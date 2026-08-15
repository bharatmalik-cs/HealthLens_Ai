import { useEffect, useState } from "react";
import { UserCheck, Loader2, Check } from "lucide-react";
import { api } from "../api";
import { colors } from "../theme";
import { Card, Button, Badge } from "../components/ui";

export default function AdminApprovalsPage() {
  const [pending, setPending] = useState<any[]>([]);
  const [approved, setApproved] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [approvingId, setApprovingId] = useState<string | null>(null);

  const refresh = () => {
    setLoading(true);
    Promise.all([api.listPendingAdmins(), api.listApprovedAdmins()])
      .then(([p, a]) => { setPending(p); setApproved(a); })
      .catch(() => {})
      .finally(() => setLoading(false));
  };

  useEffect(refresh, []);

  const approve = async (userId: string) => {
    setApprovingId(userId);
    try {
      await api.approveAdmin(userId);
      refresh();
    } finally {
      setApprovingId(null);
    }
  };

  if (loading) return <Loader2 className="animate-spin" color={colors.textMuted} />;

  return (
    <div className="space-y-5">
      <div>
        <h1 className="font-display text-2xl mb-1" style={{ color: colors.text }}>Hospital account approvals</h1>
        <p className="text-sm" style={{ color: colors.textMuted }}>
          Controls who can upload documents on a patient's behalf as hospital staff.
        </p>
      </div>

      <Card>
        <h3 className="font-display text-base mb-4" style={{ color: colors.text }}>
          Pending approval ({pending.length})
        </h3>
        {pending.length === 0 ? (
          <p className="text-sm font-mono" style={{ color: colors.textMuted }}>Nothing waiting.</p>
        ) : (
          <div className="space-y-2">
            {pending.map((p) => (
              <div key={p.id} className="flex items-center justify-between px-4 py-3 rounded-md" style={{ background: colors.bg }}>
                <div>
                  <p className="text-sm" style={{ color: colors.text }}>{p.hospital_name}</p>
                  <p className="text-xs font-mono" style={{ color: colors.textMuted }}>{p.email}</p>
                </div>
                <Button onClick={() => approve(p.id)} disabled={approvingId === p.id}>
                  {approvingId === p.id ? <Loader2 size={14} className="animate-spin" /> : <UserCheck size={14} />}
                  Approve
                </Button>
              </div>
            ))}
          </div>
        )}
      </Card>

      <Card>
        <h3 className="font-display text-base mb-4" style={{ color: colors.text }}>
          Approved hospital accounts ({approved.length})
        </h3>
        <div className="space-y-2">
          {approved.map((a) => (
            <div key={a.id} className="flex items-center justify-between px-4 py-3 rounded-md" style={{ background: colors.bg }}>
              <div>
                <p className="text-sm" style={{ color: colors.text }}>{a.hospital_name}</p>
                <p className="text-xs font-mono" style={{ color: colors.textMuted }}>{a.email}</p>
              </div>
              <Badge tone="good"><Check size={11} className="inline mr-1" />approved</Badge>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
