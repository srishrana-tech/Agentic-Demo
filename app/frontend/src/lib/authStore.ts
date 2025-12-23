import { create } from "zustand";

type User = {
  username: string;
  signedInAt: number;
  isAdmin: boolean;
};

type AuthState = {
  user: User | null;
  signIn: (user: User) => void;
  signOut: () => void;
  restoreFromStorage: () => void;
};

const AUTH_SESSION_KEY = "auth_user";

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  signIn: (user) => {
    try {
      localStorage.setItem(AUTH_SESSION_KEY, JSON.stringify(user));
    } catch {}
    set({ user });
  },
  signOut: () => {
    try {
      localStorage.removeItem(AUTH_SESSION_KEY);
    } catch {}
    set({ user: null });
  },
  restoreFromStorage: () => {
    try {
      const raw = localStorage.getItem(AUTH_SESSION_KEY);
      if (raw) {
        const parsed = JSON.parse(raw);
        if (parsed && parsed.username) {
          set({ user: parsed });
          return;
        }
      }
    } catch {}
    set({ user: null });
  },
}));

export default useAuthStore;
