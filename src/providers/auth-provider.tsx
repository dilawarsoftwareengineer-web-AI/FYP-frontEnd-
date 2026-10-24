"use client";

import { createContext, useContext, useState, useEffect, ReactNode } from "react";
import { UserRole } from "@/types/domain";
import { AuthService } from "@/features/auth/services/auth.service";
import { toast } from "sonner";

interface AuthContextType {
  user: { id: string; email: string; role: UserRole; name: string } | null;
  login: (email: string, password: string) => Promise<boolean>;
  loginAsRole: (role: UserRole) => void;
  logout: () => void;
  isAuthenticated: boolean;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthContextType["user"]>(null);
  const [isAuthenticated, setIsAuthenticated] = useState(false);

  useEffect(() => {
    // Restore session from storage on mount
    const storedUser = AuthService.getCurrentUser();
    if (storedUser) {
      setUser({
        ...storedUser,
        role: storedUser.role as UserRole,
      });
      setIsAuthenticated(true);
    }
  }, []);

  const login = async (email: string, password: string): Promise<boolean> => {
    const success = await AuthService.login(email, password);
    if (success) {
      const userData = AuthService.getCurrentUser();
      if (userData) {
        setUser({
          ...userData,
          role: userData.role as UserRole,
        });
        setIsAuthenticated(true);
        toast.success("Welcome back!");
      }
    } else {
      toast.error("Invalid credentials. Please try again.");
    }
    return success;
  };

  const loginAsRole = (role: UserRole) => {
    console.log("loginAsRole called with:", role);
    const account = accounts[role];
    console.log("Account found:", account);
    
    const userData = {
      id: account.userId,
      email: account.email,
      role: role as UserRole,
      name:
        role === "business"
          ? "TechStartup Pakistan"
          : role === "investor"
          ? "Sarah Ahmed"
          : "Platform Admin",
    };
    
    console.log("Setting user data:", userData);
    
    // Set user state immediately
    setUser(userData);
    setIsAuthenticated(true);
    
    // Also save to storage
    mockStorage.setCurrentUser(userData);
    
    console.log("Auth state updated - isAuthenticated: true");
    toast.success(`Welcome, ${role === "business" ? "Business" : role === "investor" ? "Investor" : "Admin"}!`);
  };

  const logout = () => {
    AuthService.logout();
    setUser(null);
    setIsAuthenticated(false);
    toast.success("Logged out successfully");
  };

  return (
    <AuthContext.Provider value={{ user, login, loginAsRole, logout, isAuthenticated }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
