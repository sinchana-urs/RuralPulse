"use client";

import React, { createContext, useContext, useState, useEffect } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { User, UserRole } from "./types";
import { apiService } from "./api";

interface AuthContextType {
  user: User | null;
  role: UserRole | null;
  token: string | null;
  authLoading: boolean;
  login: (token: string, user: User) => void;
  logout: () => Promise<void>;
  selectedDistrict: number | undefined;
  setSelectedDistrict: (districtCode: number | undefined) => void;
  selectedTaluk: number | undefined;
  setSelectedTaluk: (talukCode: number | undefined) => void;
}

const AuthContext = createContext<AuthContextType>({
  user: null,
  role: null,
  token: null,
  authLoading: true,
  login: () => {},
  logout: async () => {},
  selectedDistrict: undefined,
  setSelectedDistrict: () => {},
  selectedTaluk: undefined,
  setSelectedTaluk: () => {},
});

export const AuthProvider = ({ children }: { children: React.ReactNode }) => {
  const queryClient = useQueryClient();
  const [user, setUser] = useState<User | null>(null);
  const [role, setRoleState] = useState<UserRole | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [authLoading, setAuthLoading] = useState<boolean>(true);
  const [selectedDistrict, setSelectedDistrict] = useState<number | undefined>(undefined);
  const [selectedTaluk, setSelectedTaluk] = useState<number | undefined>(undefined);

  useEffect(() => {
    const savedToken = localStorage.getItem("token");
    if (!savedToken) {
      setAuthLoading(false);
      return;
    }

    setToken(savedToken);
    apiService
      .getMe()
      .then((u: User) => {
        setUser(u);
        setRoleState(u.role);
        setSelectedDistrict(u.district_code ?? undefined);
        setSelectedTaluk(u.taluk_code ?? undefined);
      })
      .catch(() => {
        localStorage.removeItem("token");
        localStorage.removeItem("role");
        setToken(null);
        setUser(null);
        setRoleState(null);
      })
      .finally(() => {
        setAuthLoading(false);
      });
  }, []);

  const login = (newToken: string, newUser: User) => {
    queryClient.clear();
    setToken(newToken);
    setUser(newUser);
    setRoleState(newUser.role);
    localStorage.setItem("token", newToken);
    localStorage.setItem("role", newUser.role);
    setSelectedDistrict(newUser.district_code ?? undefined);
    setSelectedTaluk(newUser.taluk_code ?? undefined);
    setAuthLoading(false);
  };

  const logout = async () => {
    try {
      await apiService.logout();
    } finally {
      queryClient.clear();
      setToken(null);
      setUser(null);
      setRoleState(null);
      setSelectedDistrict(undefined);
      setSelectedTaluk(undefined);
      localStorage.removeItem("token");
      localStorage.removeItem("role");
    }
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        role,
        token,
        authLoading,
        login,
        logout,
        selectedDistrict,
        setSelectedDistrict,
        selectedTaluk,
        setSelectedTaluk,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);
