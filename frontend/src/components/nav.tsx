"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useAuth } from "@/lib/auth-context";

const links = [
  { href: "/", label: "Upload", icon: UploadIcon },
  { href: "/documents/", label: "Documents", icon: DocumentsIcon },
];

export function Nav() {
  const pathname = usePathname();
  const { logout } = useAuth();

  return (
    <header
      className="sticky top-0 z-50 backdrop-blur-xl"
      style={{
        background: "rgba(248, 247, 244, 0.85)",
        borderBottom: "1px solid var(--v-border-light)",
      }}
    >
      <div className="max-w-6xl mx-auto px-6 sm:px-8 flex items-center justify-between h-16">
        <div className="flex items-center gap-10">
          {/* Brand */}
          <Link href="/" className="flex items-center gap-3 group">
            <div
              className="w-8 h-8 rounded-lg flex items-center justify-center transition-transform duration-300 group-hover:scale-105"
              style={{ background: "var(--v-green)", boxShadow: "0 2px 8px rgba(26, 122, 92, 0.25)" }}
            >
              <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
                <path d="M8 2L14 8L8 14L2 8L8 2Z" fill="white" fillOpacity="0.9" />
                <path d="M8 5L11 8L8 11L5 8L8 5Z" fill="white" fillOpacity="0.5" />
              </svg>
            </div>
            <span
              className="text-lg tracking-[0.15em] font-semibold"
              style={{ fontFamily: "var(--font-display)", color: "var(--v-text)" }}
            >
              VERIDIAN
            </span>
          </Link>

          {/* Navigation */}
          <nav className="flex items-center gap-1">
            {links.map((link) => {
              const active =
                pathname === link.href ||
                pathname === link.href.replace(/\/$/, "");
              return (
                <Link
                  key={link.href}
                  href={link.href}
                  className="relative flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all duration-200"
                  style={{
                    color: active ? "var(--v-green)" : "var(--v-text-secondary)",
                    background: active ? "var(--v-green-glow)" : "transparent",
                  }}
                  onMouseEnter={(e) => {
                    if (!active) {
                      e.currentTarget.style.color = "var(--v-text)";
                      e.currentTarget.style.background = "rgba(0,0,0,0.03)";
                    }
                  }}
                  onMouseLeave={(e) => {
                    if (!active) {
                      e.currentTarget.style.color = "var(--v-text-secondary)";
                      e.currentTarget.style.background = "transparent";
                    }
                  }}
                >
                  <link.icon active={active} />
                  {link.label}
                  {active && (
                    <span
                      className="absolute bottom-0 left-4 right-4 h-[2px] rounded-full"
                      style={{ background: "var(--v-green)" }}
                    />
                  )}
                </Link>
              );
            })}
          </nav>
        </div>

        {/* Right side */}
        <button
          onClick={logout}
          className="flex items-center gap-2 text-sm transition-all duration-200 px-3 py-1.5 rounded-lg"
          style={{ color: "var(--v-text-tertiary)" }}
          onMouseEnter={(e) => {
            e.currentTarget.style.color = "var(--v-text-secondary)";
            e.currentTarget.style.background = "rgba(0,0,0,0.03)";
          }}
          onMouseLeave={(e) => {
            e.currentTarget.style.color = "var(--v-text-tertiary)";
            e.currentTarget.style.background = "transparent";
          }}
        >
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
            <path d="M9 21H5a2 2 0 01-2-2V5a2 2 0 012-2h4" />
            <polyline points="16 17 21 12 16 7" />
            <line x1="21" y1="12" x2="9" y2="12" />
          </svg>
          Sign out
        </button>
      </div>
    </header>
  );
}

function UploadIcon({ active }: { active: boolean }) {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={active ? "2" : "1.5"} strokeLinecap="round" strokeLinejoin="round">
      <path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4" />
      <polyline points="17 8 12 3 7 8" />
      <line x1="12" y1="3" x2="12" y2="15" />
    </svg>
  );
}

function DocumentsIcon({ active }: { active: boolean }) {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={active ? "2" : "1.5"} strokeLinecap="round" strokeLinejoin="round">
      <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z" />
      <polyline points="14 2 14 8 20 8" />
      <line x1="16" y1="13" x2="8" y2="13" />
      <line x1="16" y1="17" x2="8" y2="17" />
    </svg>
  );
}
