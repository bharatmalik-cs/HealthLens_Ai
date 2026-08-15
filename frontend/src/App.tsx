import { HashRouter, Routes, Route, Link, useLocation, useNavigate } from "react-router-dom";
import { Activity, Users, ShieldAlert, MapPin, HeartPulse, UserCheck, LogOut } from "lucide-react";
import { colors } from "./theme";
import { AuthProvider, useAuth } from "./auth";
import { RequireAuth, RequireAdmin } from "./components/RequireAuth";
import LoginPage from "./pages/LoginPage";
import PatientsListPage from "./pages/PatientsListPage";
import PatientDetailPage from "./pages/PatientDetailPage";
import PopulationDashboardPage from "./pages/PopulationDashboardPage";
import EligibilityPage from "./pages/EligibilityPage";
import FacilityPage from "./pages/FacilityPage";
import EmergencyCardPage from "./pages/EmergencyCardPage";
import AdminApprovalsPage from "./pages/AdminApprovalsPage";

function Shell({ children }: { children: React.ReactNode }) {
  const location = useLocation();
  const { role, logout } = useAuth();
  const navigate = useNavigate();

  const NAV = [
    { to: "/", label: "Patients", icon: <Users size={15} /> },
    { to: "/population", label: "Population Health", icon: <Activity size={15} /> },
    { to: "/eligibility", label: "PM-JAY Check", icon: <ShieldAlert size={15} /> },
    { to: "/facilities", label: "Nearest Facility", icon: <MapPin size={15} /> },
    ...(role === "admin" ? [{ to: "/admin/approvals", label: "Hospital Approvals", icon: <UserCheck size={15} /> }] : []),
  ];

  return (
    <div className="min-h-screen w-full" style={{ background: colors.bg }}>
      <header className="border-b" style={{ borderColor: colors.border }}>
        <div className="max-w-6xl mx-auto px-6 py-5 flex items-center justify-between">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-md flex items-center justify-center" style={{ background: colors.accent }}>
              <HeartPulse size={18} color="#08201A" strokeWidth={2.5} />
            </div>
            <span className="font-display text-xl tracking-tight" style={{ color: colors.text }}>
              HealthLens <span style={{ color: colors.accent }}>AI</span>
            </span>
          </Link>
          <nav className="flex gap-2 items-center">
            {NAV.map((n) => (
              <Link
                key={n.to}
                to={n.to}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-sm font-medium transition-colors"
                style={{
                  background: location.pathname === n.to ? colors.accent : colors.surface,
                  color: location.pathname === n.to ? "#08201A" : colors.textMuted,
                  border: location.pathname === n.to ? "none" : `1px solid ${colors.border}`,
                }}
              >
                {n.icon}
                {n.label}
              </Link>
            ))}
            <button
              onClick={() => { logout(); navigate("/login"); }}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-sm"
              style={{ color: colors.textMuted, border: `1px solid ${colors.border}` }}
              title="Log out"
            >
              <LogOut size={15} />
            </button>
          </nav>
        </div>
      </header>
      <main className="max-w-6xl mx-auto px-6 py-8">{children}</main>
    </div>
  );
}

function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/emergency/:token" element={<EmergencyCardPage />} />
      <Route
        path="/*"
        element={
          <RequireAuth>
            <Shell>
              <Routes>
                <Route path="/" element={<PatientsListPage />} />
                <Route path="/patients/:id" element={<PatientDetailPage />} />
                <Route path="/population" element={<PopulationDashboardPage />} />
                <Route path="/eligibility" element={<EligibilityPage />} />
                <Route path="/facilities" element={<FacilityPage />} />
                <Route path="/admin/approvals" element={<RequireAdmin><AdminApprovalsPage /></RequireAdmin>} />
              </Routes>
            </Shell>
          </RequireAuth>
        }
      />
    </Routes>
  );
}

export default function App() {
  return (
    <HashRouter>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </HashRouter>
  );
}
