import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { api } from "./api";

interface AuthState {
  token: string | null;
  role: "patient" | "admin" | null;
  patientId: string | null;
  isApproved: boolean | null;
  loading: boolean;
}

interface AuthContextValue extends AuthState {
  loginPatient: (email: string, password: string) => Promise<void>;
  loginAdmin: (email: string, password: string) => Promise<void>;
  signupPatient: (data: any) => Promise<void>;
  signupAdmin: (data: any) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

const STORAGE_KEY = "healthlens_auth";

function saveAuth(token: string, role: string, patientId: string | null, isApproved: boolean | null) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify({ token, role, patientId, isApproved }));
}

function loadAuth(): Partial<AuthState> {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return {};
    return JSON.parse(raw);
  } catch {
    return {};
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<AuthState>({
    token: null, role: null, patientId: null, isApproved: null, loading: true,
  });

  useEffect(() => {
    const saved = loadAuth();
    if (saved.token) {
      setState({
        token: saved.token,
        role: (saved.role as any) ?? null,
        patientId: saved.patientId ?? null,
        isApproved: saved.isApproved ?? null,
        loading: false,
      });
    } else {
      setState((s) => ({ ...s, loading: false }));
    }
  }, []);

  const applyAuthResponse = (resp: any) => {
    saveAuth(resp.access_token, resp.role, resp.patient_id ?? null, resp.is_approved ?? null);
    setState({
      token: resp.access_token, role: resp.role, patientId: resp.patient_id ?? null,
      isApproved: resp.is_approved ?? null, loading: false,
    });
  };

  const loginPatient = async (email: string, password: string) => {
    applyAuthResponse(await api.login(email, password));
  };
  const loginAdmin = loginPatient; // same endpoint, role comes back from the server

  const signupPatient = async (data: any) => {
    applyAuthResponse(await api.signupPatient(data));
  };
  const signupAdmin = async (data: any) => {
    applyAuthResponse(await api.signupAdmin(data));
  };

  const logout = () => {
    localStorage.removeItem(STORAGE_KEY);
    setState({ token: null, role: null, patientId: null, isApproved: null, loading: false });
  };

  return (
    <AuthContext.Provider value={{ ...state, loginPatient, loginAdmin, signupPatient, signupAdmin, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
