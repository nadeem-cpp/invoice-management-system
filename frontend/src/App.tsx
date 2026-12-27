import { Navigate, Route, Routes } from "react-router";
import { useAuth } from "./context/AuthContext";
import { AuthProvider } from "./context/AuthContext";
import { SettingsProvider } from "./context/SettingsContext";
import AppLayout from "./layouts/AppLayout";
import PublicLayout from "./layouts/PublicLayout";
import Login from "./pages/Login";
import Signup from "./pages/Signup";
import Setup from "./pages/Setup";
import NewInvoice from "./pages/NewInvoice";
import Invoices from "./pages/Invoices";
import Items from "./pages/Items";
import Settings from "./pages/Settings";

// "/" has no page of its own: go to the dashboard when logged in, otherwise to login.
function RootRedirect() {
  const { loggedIn, ready } = useAuth();
  if (!ready) return null;
  return <Navigate to={loggedIn ? "/dashboard" : "/auth/login"} replace />;
}

export default function App() {
  return (
    <AuthProvider>
      <SettingsProvider>
        <Routes>
          <Route index element={<RootRedirect />} />
          <Route element={<PublicLayout />}>
            <Route path="auth/login" element={<Login />} />
            <Route path="auth/signup" element={<Signup />} />
            <Route path="setup" element={<Setup />} />
          </Route>
          <Route element={<AppLayout />}>
            <Route path="dashboard" element={<NewInvoice />} />
            <Route path="invoices" element={<Invoices />} />
            <Route path="items" element={<Items />} />
            <Route path="settings" element={<Settings />} />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </SettingsProvider>
    </AuthProvider>
  );
}
