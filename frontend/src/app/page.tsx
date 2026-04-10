"use client";

import { useState } from "react";
import { AuthProvider, useAuth } from "@/lib/auth-context";
import { LoginForm } from "@/components/login-form";
import { RegisterForm } from "@/components/register-form";
import { Nav } from "@/components/nav";
import { UploadCard } from "@/components/upload-card";

function UploadPage() {
  const { isAuthenticated } = useAuth();
  const [view, setView] = useState<"login" | "register">("login");

  if (!isAuthenticated) {
    if (view === "register") {
      return (
        <RegisterForm
          onRegistered={() => setView("login")}
          onBackToLogin={() => setView("login")}
        />
      );
    }
    return <LoginForm onSwitchToRegister={() => setView("register")} />;
  }

  return (
    <div className="min-h-screen" style={{ background: "var(--v-bg)" }}>
      <Nav />
      <main className="max-w-2xl mx-auto px-6 sm:px-8 py-10">
        <div className="mb-8 animate-fade-up">
          <h2
            className="text-2xl font-semibold"
            style={{ fontFamily: "var(--font-display)", color: "var(--v-text)" }}
          >
            Upload Document
          </h2>
          <p className="text-sm mt-1.5" style={{ color: "var(--v-text-tertiary)" }}>
            Upload tally sheets, invoices, or delivery slips for AI processing
          </p>
        </div>
        <div className="animate-fade-up delay-1" style={{ opacity: 0 }}>
          <UploadCard />
        </div>
      </main>
    </div>
  );
}

export default function Page() {
  return (
    <AuthProvider>
      <UploadPage />
    </AuthProvider>
  );
}
