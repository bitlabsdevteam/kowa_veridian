"use client";

import { useState } from "react";
import { register } from "@/lib/api";

interface RegisterFormProps {
  onRegistered: () => void;
  onBackToLogin: () => void;
}

export function RegisterForm({ onRegistered, onBackToLogin }: RegisterFormProps) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await register(email, password, displayName);
      onRegistered();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Registration failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div
      className="min-h-screen flex items-center justify-center relative overflow-hidden"
      style={{ background: "var(--v-bg)" }}
    >
      {/* Decorative background elements */}
      <div className="absolute inset-0 overflow-hidden pointer-events-none">
        <div
          className="absolute -top-[40%] -right-[20%] w-[70%] h-[70%] rounded-full opacity-[0.04]"
          style={{ background: "radial-gradient(circle, var(--v-green) 0%, transparent 70%)" }}
        />
        <div
          className="absolute -bottom-[30%] -left-[15%] w-[50%] h-[50%] rounded-full opacity-[0.03]"
          style={{ background: "radial-gradient(circle, var(--v-green) 0%, transparent 70%)" }}
        />
      </div>

      <div className="w-full max-w-sm px-6 relative animate-fade-up">
        {/* Brand */}
        <div className="text-center mb-10">
          <div
            className="w-14 h-14 rounded-2xl mx-auto mb-5 flex items-center justify-center"
            style={{
              background: "var(--v-green)",
              boxShadow: "0 4px 20px rgba(26, 122, 92, 0.3)",
            }}
          >
            <svg width="24" height="24" viewBox="0 0 16 16" fill="none">
              <path d="M8 2L14 8L8 14L2 8L8 2Z" fill="white" fillOpacity="0.9" />
              <path d="M8 5L11 8L8 11L5 8L8 5Z" fill="white" fillOpacity="0.5" />
            </svg>
          </div>
          <h1
            className="text-3xl font-semibold tracking-[0.2em]"
            style={{ fontFamily: "var(--font-display)", color: "var(--v-text)" }}
          >
            VERIDIAN
          </h1>
          <p
            className="text-sm mt-2 tracking-wide"
            style={{ color: "var(--v-text-tertiary)" }}
          >
            Create your account
          </p>
        </div>

        {/* Form card */}
        <form
          onSubmit={handleSubmit}
          className="rounded-2xl p-7 space-y-5 animate-scale-in"
          style={{
            background: "var(--v-surface)",
            border: "1px solid var(--v-border-light)",
            boxShadow: "var(--v-shadow-lg)",
          }}
        >
          <div>
            <label
              className="block text-xs font-medium tracking-wide uppercase mb-2"
              style={{ color: "var(--v-text-tertiary)" }}
            >
              Display Name
            </label>
            <input
              type="text"
              value={displayName}
              onChange={(e) => setDisplayName(e.target.value)}
              placeholder="e.g. David B"
              className="w-full px-4 py-2.5 rounded-lg text-sm transition-all duration-200 outline-none"
              style={{
                background: "var(--v-bg)",
                border: "1px solid var(--v-border)",
                color: "var(--v-text)",
              }}
              onFocus={(e) => {
                e.currentTarget.style.borderColor = "var(--v-green)";
                e.currentTarget.style.boxShadow = "0 0 0 3px var(--v-green-glow)";
              }}
              onBlur={(e) => {
                e.currentTarget.style.borderColor = "var(--v-border)";
                e.currentTarget.style.boxShadow = "none";
              }}
              required
            />
          </div>
          <div>
            <label
              className="block text-xs font-medium tracking-wide uppercase mb-2"
              style={{ color: "var(--v-text-tertiary)" }}
            >
              Email
            </label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
              className="w-full px-4 py-2.5 rounded-lg text-sm transition-all duration-200 outline-none"
              style={{
                background: "var(--v-bg)",
                border: "1px solid var(--v-border)",
                color: "var(--v-text)",
              }}
              onFocus={(e) => {
                e.currentTarget.style.borderColor = "var(--v-green)";
                e.currentTarget.style.boxShadow = "0 0 0 3px var(--v-green-glow)";
              }}
              onBlur={(e) => {
                e.currentTarget.style.borderColor = "var(--v-border)";
                e.currentTarget.style.boxShadow = "none";
              }}
              required
            />
          </div>
          <div>
            <label
              className="block text-xs font-medium tracking-wide uppercase mb-2"
              style={{ color: "var(--v-text-tertiary)" }}
            >
              Password
            </label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Min 8 characters"
              className="w-full px-4 py-2.5 rounded-lg text-sm transition-all duration-200 outline-none"
              style={{
                background: "var(--v-bg)",
                border: "1px solid var(--v-border)",
                color: "var(--v-text)",
              }}
              onFocus={(e) => {
                e.currentTarget.style.borderColor = "var(--v-green)";
                e.currentTarget.style.boxShadow = "0 0 0 3px var(--v-green-glow)";
              }}
              onBlur={(e) => {
                e.currentTarget.style.borderColor = "var(--v-border)";
                e.currentTarget.style.boxShadow = "none";
              }}
              required
              minLength={8}
            />
          </div>

          {error && (
            <div
              className="text-sm rounded-lg px-4 py-2.5"
              style={{ background: "var(--v-status-error-bg)", color: "var(--v-status-error)" }}
            >
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full py-3 text-white text-sm font-medium rounded-lg transition-all duration-200 disabled:opacity-50"
            style={{
              background: "var(--v-green)",
              boxShadow: "0 2px 8px rgba(26, 122, 92, 0.25)",
            }}
            onMouseEnter={(e) => {
              if (!loading) {
                e.currentTarget.style.background = "var(--v-green-light)";
                e.currentTarget.style.boxShadow = "0 4px 16px rgba(26, 122, 92, 0.35)";
                e.currentTarget.style.transform = "translateY(-1px)";
              }
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.background = "var(--v-green)";
              e.currentTarget.style.boxShadow = "0 2px 8px rgba(26, 122, 92, 0.25)";
              e.currentTarget.style.transform = "translateY(0)";
            }}
          >
            {loading ? "Creating account..." : "Create account"}
          </button>
        </form>

        {/* Back to login */}
        <p
          className="text-center text-sm mt-6"
          style={{ color: "var(--v-text-secondary)" }}
        >
          Already have an account?{" "}
          <button
            type="button"
            onClick={onBackToLogin}
            className="font-medium underline underline-offset-2 transition-colors duration-200 cursor-pointer"
            style={{ color: "var(--v-green)" }}
          >
            Sign in
          </button>
        </p>
      </div>
    </div>
  );
}
