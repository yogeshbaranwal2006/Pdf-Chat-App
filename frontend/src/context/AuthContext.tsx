import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";

import { api, tokenStorage } from "@/lib/axios";
import type { User } from "@/lib/types";

interface AuthContextValue {
  user: User | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  login: (email: string, password: string) => Promise<void>;
  signup: (email: string, password: string, fullName: string) => Promise<void>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const navigate = useNavigate();

  const fetchProfile = async () => {
    const { data } = await api.get<User>("/users/me");
    setUser(data);
    return data;
  };

  useEffect(() => {
    const init = async () => {
      if (tokenStorage.getAccess()) {
        try {
          await fetchProfile();
        } catch {
          tokenStorage.clear();
        }
      }
      setIsLoading(false);
    };
    init();
  }, []);

  const login = async (email: string, password: string) => {
    const { data } = await api.post("/auth/login", { email, password });
    tokenStorage.set(data.access_token, data.refresh_token);
    await fetchProfile();
    toast.success("Welcome back!");
    navigate("/dashboard");
  };

  const signup = async (email: string, password: string, fullName: string) => {
    await api.post("/auth/signup", { email, password, full_name: fullName });
    toast.success("Account created. Please log in.");
    navigate("/login");
  };

  const logout = async () => {
    try {
      await api.post("/auth/logout");
    } catch {
      // ignore network errors on logout
    }
    tokenStorage.clear();
    setUser(null);
    navigate("/login");
  };

  const refreshUser = async () => {
    await fetchProfile();
  };

  return (
    <AuthContext.Provider
      value={{ user, isLoading, isAuthenticated: !!user, login, signup, logout, refreshUser }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
