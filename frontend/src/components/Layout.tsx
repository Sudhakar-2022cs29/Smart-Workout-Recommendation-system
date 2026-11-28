import { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  Activity,
  BarChart3,
  CalendarDays,
  Dumbbell,
  History,
  LayoutDashboard,
  LogOut,
  Menu,
  Moon,
  Sun,
  User as UserIcon,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";

const NAV = [
  { to: "/app", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/app/recommender", label: "Recommender", icon: Dumbbell },
  { to: "/app/plan", label: "Workout Plan", icon: CalendarDays },
  { to: "/app/history", label: "History", icon: History },
  { to: "/app/analytics", label: "Analytics", icon: BarChart3 },
  { to: "/app/profile", label: "Profile", icon: UserIcon },
];

function Brand() {
  return (
    <div className="flex items-center gap-2">
      <span className="grid h-9 w-9 place-items-center rounded-xl bg-brand-500 text-slate-950">
        <Dumbbell className="h-5 w-5" />
      </span>
      <div className="leading-tight">
        <p className="text-sm font-bold text-slate-900 dark:text-white">SmartFit AI</p>
        <p className="text-[11px] muted">Workout Recommender</p>
      </div>
    </div>
  );
}

export default function Layout() {
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  const navLinks = (
    <nav className="flex flex-col gap-1">
      {NAV.map(({ to, label, icon: Icon, end }) => (
        <NavLink
          key={to}
          to={to}
          end={end}
          onClick={() => setOpen(false)}
          className={({ isActive }) =>
            `flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition ${
              isActive
                ? "bg-brand-500/15 text-brand-700 dark:text-brand-300"
                : "text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-white/5"
            }`
          }
        >
          <Icon className="h-4 w-4" />
          {label}
        </NavLink>
      ))}
    </nav>
  );

  return (
    <div className="min-h-screen lg:grid lg:grid-cols-[260px_1fr]">
      {/* Sidebar (desktop) */}
      <aside className="hidden border-r border-slate-200 bg-white px-4 py-5 lg:flex lg:flex-col dark:border-white/5 dark:bg-white/[0.02]">
        <Brand />
        <div className="mt-8 flex-1">{navLinks}</div>
        <p className="muted text-[11px] leading-relaxed">
          General fitness information only. Not medical advice.
        </p>
      </aside>

      {/* Mobile drawer */}
      {open && (
        <div className="fixed inset-0 z-40 lg:hidden">
          <div className="absolute inset-0 bg-slate-900/50" onClick={() => setOpen(false)} />
          <div className="absolute left-0 top-0 h-full w-72 bg-white px-4 py-5 dark:bg-surface">
            <div className="flex items-center justify-between">
              <Brand />
              <button aria-label="Close menu" onClick={() => setOpen(false)} className="btn-ghost px-2 py-2">
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="mt-6">{navLinks}</div>
          </div>
        </div>
      )}

      <div className="flex min-h-screen flex-col">
        <header className="sticky top-0 z-30 flex items-center justify-between gap-3 border-b border-slate-200 bg-white/80 px-4 py-3 backdrop-blur sm:px-6 dark:border-white/5 dark:bg-surface/80">
          <div className="flex items-center gap-3">
            <button
              aria-label="Open menu"
              onClick={() => setOpen(true)}
              className="btn-ghost px-2 py-2 lg:hidden"
            >
              <Menu className="h-4 w-4" />
            </button>
            <div className="hidden items-center gap-2 text-sm muted sm:flex">
              <Activity className="h-4 w-4 text-brand-500" />
              AI-powered, data-driven recommendations
            </div>
          </div>
          <div className="flex items-center gap-2">
            <button
              aria-label="Toggle theme"
              onClick={toggleTheme}
              className="btn-ghost px-2.5 py-2"
            >
              {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
            <div className="hidden items-center gap-2 rounded-xl border border-slate-200 px-3 py-1.5 sm:flex dark:border-white/10">
              <span className="grid h-6 w-6 place-items-center rounded-full bg-brand-500/20 text-xs font-bold text-brand-700 dark:text-brand-300">
                {user?.full_name?.[0]?.toUpperCase() ?? "U"}
              </span>
              <span className="max-w-[140px] truncate text-sm">{user?.full_name}</span>
            </div>
            <button onClick={handleLogout} className="btn-ghost px-2.5 py-2" aria-label="Log out">
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        </header>

        <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-6 sm:px-6 sm:py-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
