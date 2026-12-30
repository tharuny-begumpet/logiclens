import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { RoleProtectedRoute } from "./components/RoleProtectedRoute";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { ThemeProvider } from "./context/ThemeContext";
import { AchievementsPage } from "./pages/AchievementsPage";
import { AdminPage } from "./pages/AdminPage";
import { DashboardPage } from "./pages/DashboardPage";
import { ForgotPasswordPage } from "./pages/ForgotPasswordPage";
import { LoginPage } from "./pages/LoginPage";
import { ProblemsPage } from "./pages/ProblemsPage";
import { ProfilePage } from "./pages/ProfilePage";
import { RegisterPage } from "./pages/RegisterPage";
import { ReplaysPage } from "./pages/ReplaysPage";
import { ReportsPage } from "./pages/ReportsPage";
import { ResetPasswordPage } from "./pages/ResetPasswordPage";
import { RevisionPage } from "./pages/RevisionPage";
import { RoadmapPage } from "./pages/RoadmapPage";
import { CodingBankPage } from "./pages/CodingBankPage";
import { CodingCustomProblemPage } from "./pages/CodingCustomProblemPage";
import { CodingDebugPage } from "./pages/CodingDebugPage";
import { CodingHubPage } from "./pages/CodingHubPage";
import { CodingWorkspacePage } from "./pages/CodingWorkspacePage";
import { SignalFoundryPage } from "./pages/SignalFoundryPage";
import { VisualizationPlaygroundPage } from "./pages/VisualizationPlaygroundPage";
import { InterviewPage } from "./pages/InterviewPage";
import { JournalPage } from "./pages/JournalPage";
import { LeaderboardPage } from "./pages/LeaderboardPage";
import { MentorPage } from "./pages/MentorPage";
import { WorkspacePage } from "./pages/WorkspacePage";

function RootRedirect() {
  const { isAuthenticated, isLoading } = useAuth();
  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-950 text-slate-300">
        <p className="text-sm">Loading LogicLens...</p>
      </div>
    );
  }
  return <Navigate to={isAuthenticated ? "/dashboard" : "/login"} replace />;
}

export function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<RootRedirect />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/forgot-password" element={<ForgotPasswordPage />} />
            <Route path="/reset-password" element={<ResetPasswordPage />} />

            <Route element={<ProtectedRoute />}>
              <Route path="/coding" element={<CodingHubPage />} />
              <Route path="/coding/problems" element={<CodingBankPage />} />
              <Route path="/coding/custom" element={<CodingCustomProblemPage />} />
              <Route path="/coding/debug" element={<CodingDebugPage />} />
              <Route path="/coding/workspace/:id" element={<CodingWorkspacePage />} />
              <Route path="/dashboard" element={<DashboardPage />} />
              <Route path="/profile" element={<ProfilePage />} />
              <Route path="/problems" element={<ProblemsPage />} />
              <Route path="/roadmap" element={<RoadmapPage />} />
              <Route path="/revision" element={<RevisionPage />} />
              <Route path="/replays" element={<ReplaysPage />} />
              <Route path="/journal" element={<JournalPage />} />
              <Route path="/interview" element={<InterviewPage />} />
              <Route path="/reports" element={<ReportsPage />} />
              <Route path="/signal-foundry" element={<SignalFoundryPage />} />
              <Route path="/playground" element={<VisualizationPlaygroundPage />} />
              <Route path="/leaderboard" element={<LeaderboardPage />} />
              <Route path="/achievements" element={<AchievementsPage />} />
              <Route element={<RoleProtectedRoute allowedRoles={["mentor", "admin"]} />}>
                <Route path="/mentor" element={<MentorPage />} />
              </Route>
              <Route element={<RoleProtectedRoute allowedRoles={["admin"]} />}>
                <Route path="/admin" element={<AdminPage />} />
              </Route>
              <Route path="/workspace/:id" element={<WorkspacePage />} />
            </Route>

            <Route path="*" element={<RootRedirect />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </ThemeProvider>
  );
}

export default App;
