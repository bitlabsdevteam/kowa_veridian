"use client";

import { AuthProvider, useAuth } from "@/lib/auth-context";
import { LoginForm } from "@/components/login-form";
import { Nav } from "@/components/nav";
import { DocumentList } from "@/components/document-list";

function DocumentsPage() {
  const { isAuthenticated } = useAuth();

  if (!isAuthenticated) return <LoginForm />;

  return (
    <div className="min-h-screen">
      <Nav />
      <main className="max-w-5xl mx-auto px-4 sm:px-6 py-8">
        <div className="mb-6">
          <h2 className="text-xl font-semibold text-slate-900">Documents</h2>
          <p className="text-sm text-slate-500 mt-1">
            View and track all uploaded documents
          </p>
        </div>
        <DocumentList />
      </main>
    </div>
  );
}

export default function Page() {
  return (
    <AuthProvider>
      <DocumentsPage />
    </AuthProvider>
  );
}
