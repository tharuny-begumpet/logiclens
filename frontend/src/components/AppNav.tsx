import { NavLink } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

interface NavLinkDef {
  to: string;
  label: string;
  roles?: string[]; // when set, show only if user has one of these roles
}

const NAV_LINKS: ReadonlyArray<NavLinkDef> = [
  { to: "/dashboard", label: "Dashboard" },
  { to: "/coding", label: "Coding IDE" },
  { to: "/playground", label: "Visualizer" },
  { to: "/signal-foundry", label: "Signal Foundry" },
  { to: "/problems", label: "Problems" },
  { to: "/roadmap", label: "Roadmap" },
  { to: "/revision", label: "Revision" },
  { to: "/replays", label: "Replays" },
  { to: "/journal", label: "Journal" },
  { to: "/interview", label: "Mock Interview" },
  { to: "/reports", label: "Weekly Report" },
  { to: "/leaderboard", label: "Leaderboard" },
  { to: "/achievements", label: "Achievements" },
  { to: "/mentor", label: "Mentor", roles: ["mentor", "admin"] },
  { to: "/admin", label: "Admin", roles: ["admin"] },
];

export function AppNav() {
  const { hasRole, isAuthenticated } = useAuth();

  if (!isAuthenticated) {
    return null;
  }

  const visibleLinks = NAV_LINKS.filter((link) => {
    if (!link.roles) {
      return true;
    }
    return hasRole(...(link.roles as ("student" | "mentor" | "admin")[]));
  });

  return (
    <nav aria-label="Primary" className="flex flex-wrap items-center gap-1.5">
      {visibleLinks.map((link) => (
        <NavLink
          key={link.to}
          to={link.to}
          className={({ isActive }) =>
            `rounded-lg px-3 py-1.5 text-xs font-semibold transition sm:text-sm ${
              isActive
                ? "bg-indigo-500 text-white shadow-sm"
                : "border border-slate-200 bg-white text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300 dark:hover:bg-slate-800"
            }`
          }
        >
          {link.label}
        </NavLink>
      ))}
    </nav>
  );
}
