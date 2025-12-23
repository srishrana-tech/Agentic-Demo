import React, { useState } from "react";
import useAuthStore from "@/lib/authStore";
import { motion } from "framer-motion";
import {
  Card,
  CardHeader,
  CardTitle,
  CardDescription,
  CardContent
} from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Eye, EyeOff } from "lucide-react";
import bcrypt from "bcryptjs";
import VALID_USERS from "@/data/users";

type User = {
  username: string;
  signedInAt: number;
  isAdmin:boolean;
};

const AUTH_SESSION_KEY = "auth_user";
type SignInProps = {
  classname?: string;
};
const SignIn: React.FC<SignInProps> = ({classname}) => {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showPassword, setShowPassword] = useState(false);
  
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    const uname = username.trim().toLowerCase();
    const pass = password.trim();
    if (!uname || !pass) {
      setError("Please enter both username and password.");
      return;
    }

    setSubmitting(true);
    try {
      const userExists = VALID_USERS.hasOwnProperty(uname);
      if (!userExists) {
        setError("No such user. Please contact the administrator.");
        return;
      }

      const expectedHash = VALID_USERS[uname].passwordHash;
      const result = await bcrypt.compare(pass, expectedHash);
      if (result === false) {
        setError("Incorrect password. Please try again.");
        return;
      }

      const user: User = { username: uname, signedInAt: Date.now(), isAdmin: VALID_USERS[uname].isAdmin };
      // Persist via zustand auth store
      try {
        const signIn = useAuthStore.getState().signIn;
        signIn(user);
      } catch {
        // fallback to localStorage if store not available for some reason
        try { localStorage.setItem(AUTH_SESSION_KEY, JSON.stringify(user)); } catch {}
      }


    } finally {
      setSubmitting(false);
    }
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5, ease: "easeOut" }}
      className={`w-full max-w-md ${classname}`}
    >
      <Card className="border-blue-500/30 bg-blue-950/30 backdrop-blur-md text-blue-100 shadow-2xl shadow-blue-500/10">
        <CardHeader>
          <CardTitle className="text-sky-300">Welcome back !</CardTitle>
          <CardDescription className="text-blue-200/70">
            Sign in to continue to agentic dashboard
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="grid gap-2">
              <Label htmlFor="username" className="text-blue-200">
                Username
              </Label>
              <Input
                id="username"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="Enter your username"
                autoComplete="username"
                className="bg-slate-900/50 border-blue-500/30 text-blue-100 placeholder:text-blue-300/40"
              />
            </div>

            <div className="grid gap-2">
              <Label htmlFor="password" className="text-blue-200">
                Password
              </Label>
              <div className="relative">
                <Input
                  id="password"
                  type={showPassword ? "text" : "password"}
                  value={password}
                  autoComplete="current-password"
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="********"
                  className="bg-slate-900/50 border-blue-500/30 text-blue-100 placeholder:text-blue-300/40 pr-10"
                />
                {
                    password && (
                        <button
                        type="button"
                        onClick={() => setShowPassword(!showPassword)}
                        className="absolute right-3 top-1/2 transform -translate-y-1/2 text-white hover:text-blue-300 transition-colors"
                        >
                        {showPassword ? (
                            <EyeOff className="h-4 w-4" />
                        ) : (
                            <Eye className="h-4 w-4" />
                        )}
                        </button>
                    )
                }
              </div>
            </div>

            {error && (
              <div className="text-rose-300 text-sm bg-rose-900/30 border border-rose-500/30 rounded-md p-2">
                {error}
              </div>
            )}

            <Button
              type="submit"
              className="w-full bg-sky-600 hover:bg-sky-500 text-white"
              disabled={submitting}
            >
              {submitting ? "Signing in…" : "Sign In"}
            </Button>
          </form>
        </CardContent>
      </Card>
    </motion.div>
  );
};

export default SignIn;
