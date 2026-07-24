import React from "react";
import { NavLink } from "react-router-dom";
import { ShieldCheck } from "lucide-react";

const navLinkClass = ({ isActive }) =>
  `rounded-lg px-3 py-1.5 text-sm font-medium transition-colors ${
    isActive ? "bg-primary-soft text-primary-dark" : "text-muted hover:text-ink"
  }`;

export default function Header() {
  return (
    <header className="border-b border-line bg-surface">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-3.5">
        <div className="flex items-center gap-2.5">
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary text-white">
            <ShieldCheck size={17} strokeWidth={2.25} />
          </span>
          <div className="leading-tight">
            <p className="text-sm font-bold tracking-tight text-ink">AIVOA</p>
            <p className="text-[11px] text-muted">Customer Complaint Management</p>
          </div>
        </div>
        <nav className="flex items-center gap-1">
          <NavLink to="/" end className={navLinkClass}>
            Log Complaint
          </NavLink>
          <NavLink to="/dashboard" className={navLinkClass}>
            Dashboard
          </NavLink>
        </nav>
      </div>
    </header>
  );
}
