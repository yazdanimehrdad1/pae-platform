import { lazy, Suspense } from "react";
import { Routes, Route, Navigate, useLocation } from "react-router-dom";
import { DashboardLayout } from "./layout/DashboardLayout";
import { ErrorBoundary } from "./ErrorBoundary";

const Login = lazy(() => import("@/features/auth/LoginPage"));
const Historian = lazy(() => import("@/features/historian/HistorianPage"));
const LiveData = lazy(() => import("@/features/live-data/LiveDataPage"));
const Alarms = lazy(() => import("@/features/alarms/AlarmsPage"));
const Sites = lazy(() => import("@/features/sites/SitesPage"));
const ManageSites = lazy(() => import("@/features/sites/ManageSitesPage"));
const SiteDashboard = lazy(() => import("@/features/site-dashboard/SiteDashboardPage"));
// The ranked dashboards an expanded site card steps through on the Sites page (app/ joins the two features).
const SiteRankedDashboards = lazy(() => import("@/features/site-dashboard/SiteRankedDashboards"));
const SiteDevices = lazy(() => import("@/features/sites/SiteDevicesPage"));
const ManageDevices = lazy(() => import("@/features/sites/ManageDevicesPage"));
const DeviceDetails = lazy(() => import("@/features/devices/DeviceDetailsPage"));
const Reports = lazy(() => import("@/features/reports/ReportsPage"));
const ReportView = lazy(() => import("@/features/reports/ReportViewPage"));
const ReportBuilder = lazy(() => import("@/features/reports/ReportBuilderPage"));
const SLD = lazy(() => import("@/features/sld/SLDPage"));
const Simulation = lazy(() => import("@/features/simulation/SimulationPage"));
// The optimizer: a landing page with its two tools, BESS sizing and running the EMS optimization.
const Optimizer = lazy(() => import("@/features/sizing/OptimizerHomePage"));
const Sizing = lazy(() => import("@/features/sizing/SizingPage"));
const RunOptimization = lazy(() => import("@/features/sizing/RunOptimizationPage"));
// The problem behind a result, written out with its numbers.
const LpFormulation = lazy(() => import("@/features/sizing/LpFormulationPage"));
const SizingFormulation = lazy(() => import("@/features/sizing/SizingFormulationPage"));
const NotesPage = lazy(() => import("@/features/notes/NotesPage"));
const Assistant = lazy(() => import("@/features/assistant/AssistantPage"));
const Settings = lazy(() => import("@/features/settings/SettingsPage"));
const Users = lazy(() => import("@/features/users/UsersPage"));
const SiteProfiles = lazy(() => import("@/features/site-profiles/SiteProfilesPage"));
const SiteProfileDetail = lazy(() => import("@/features/site-profiles/SiteProfileDetailPage"));
const AuditLog = lazy(() => import("@/features/audit/AuditLogPage"));
const NotFound = lazy(() => import("./NotFoundPage"));

const PageLoader = () => (
  <div className="flex items-center justify-center h-full">
    <div className="w-6 h-6 border-2 border-primary border-t-transparent rounded-full animate-spin" />
  </div>
);

// BESS Sizing moved under the optimizer: old links (bookmarks, ?study=) still land on it.
const SizingMoved = () => {
  const location = useLocation();
  return <Navigate to={`/optimizer/sizing${location.search}`} replace />;
};

export const AppRoutes = () => {
  const location = useLocation();

  // Keyed on the path so navigating away from a page that crashed renders the next page.
  return (
    <ErrorBoundary key={location.pathname}>
      <Suspense fallback={<PageLoader />}>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/" element={<Navigate to="/sites" replace />} />
          <Route path="/alarms" element={<DashboardLayout><Alarms /></DashboardLayout>} />
          <Route path="/health" element={<Navigate to="/alarms" replace />} />
          <Route path="/historian" element={<DashboardLayout><Historian /></DashboardLayout>} />
          <Route path="/live-data" element={<DashboardLayout><LiveData /></DashboardLayout>} />
          <Route path="/sites" element={<DashboardLayout><Sites SiteDetail={SiteRankedDashboards} /></DashboardLayout>} />
          <Route path="/sites/manage" element={<DashboardLayout><ManageSites /></DashboardLayout>} />
          <Route path="/sites/:siteId" element={<DashboardLayout><SiteDashboard /></DashboardLayout>} />
          <Route path="/site-devices" element={<DashboardLayout><SiteDevices /></DashboardLayout>} />
          <Route path="/site-devices/manage" element={<DashboardLayout><ManageDevices /></DashboardLayout>} />
          <Route path="/devices/:deviceId" element={<DashboardLayout><DeviceDetails /></DashboardLayout>} />
          <Route path="/reports" element={<DashboardLayout><Reports /></DashboardLayout>} />
          <Route path="/reports/:siteId/runs/:runId" element={<DashboardLayout><ReportView /></DashboardLayout>} />
          <Route path="/reports/:siteId/builder" element={<DashboardLayout><ReportBuilder /></DashboardLayout>} />
          <Route path="/sld" element={<DashboardLayout><SLD /></DashboardLayout>} />
          <Route path="/simulation" element={<DashboardLayout><Simulation /></DashboardLayout>} />
          <Route path="/optimizer" element={<DashboardLayout><Optimizer /></DashboardLayout>} />
          <Route path="/optimizer/sizing" element={<DashboardLayout><Sizing /></DashboardLayout>} />
          <Route path="/optimizer/run" element={<DashboardLayout><RunOptimization /></DashboardLayout>} />
          <Route path="/optimizer/run/formulation" element={<DashboardLayout><LpFormulation /></DashboardLayout>} />
          <Route path="/optimizer/sizing/formulation" element={<DashboardLayout><SizingFormulation /></DashboardLayout>} />
          <Route path="/sizing" element={<SizingMoved />} />
          <Route path="/users" element={<DashboardLayout><Users /></DashboardLayout>} />
          <Route path="/site-profiles" element={<DashboardLayout><SiteProfiles /></DashboardLayout>} />
          <Route path="/site-profiles/:siteId" element={<DashboardLayout><SiteProfileDetail /></DashboardLayout>} />
          <Route path="/audit" element={<DashboardLayout><AuditLog /></DashboardLayout>} />
          <Route path="/settings" element={<DashboardLayout><Settings /></DashboardLayout>} />
          <Route path="/notes" element={<DashboardLayout><NotesPage /></DashboardLayout>} />
          <Route path="/assistant" element={<DashboardLayout><Assistant /></DashboardLayout>} />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </Suspense>
    </ErrorBoundary>
  );
};
