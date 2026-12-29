import { useCallback, useEffect, useState } from 'react';
import { Header } from './components/Header';
import { Sidebar } from './components/Sidebar';
import { ToastContainer } from './components/Toast';
import { useTheme } from './hooks/useTheme';
import { useToast } from './hooks/useToast';
import { AboutPage } from './pages/AboutPage';
import { AnalyzerPage } from './pages/AnalyzerPage';
import { DashboardPage } from './pages/DashboardPage';
import { HistoryPage } from './pages/HistoryPage';
import { ModelPerformancePage } from './pages/ModelPerformancePage';
import { api } from './services/api';

export function App() {
  const [activePage, setActivePage] = useState('dashboard');
  const [menuOpen, setMenuOpen] = useState(false);
  const [health, setHealth] = useState(null);
  const [analytics, setAnalytics] = useState(null);
  const [metricsData, setMetricsData] = useState(null);
  const [loadingAnalytics, setLoadingAnalytics] = useState(true);
  const [loadingMetrics, setLoadingMetrics] = useState(true);
  const [historyRefreshToken, setHistoryRefreshToken] = useState(0);

  const { scheme, setScheme } = useTheme();
  const { toasts, addToast, dismissToast } = useToast();

  const refreshLiveData = useCallback(async () => {
    setLoadingAnalytics(true);
    try {
      const [healthRes, analyticsRes] = await Promise.all([
        api.getHealth(),
        api.getAnalytics(),
      ]);
      setHealth(healthRes);
      setAnalytics(analyticsRes);
    } catch (error) {
      addToast(error.message || 'Unable to connect to SpamShield API.', 'error');
    } finally {
      setLoadingAnalytics(false);
    }
  }, [addToast]);

  const loadMetrics = useCallback(async () => {
    setLoadingMetrics(true);
    try {
      const data = await api.getModelMetrics();
      setMetricsData(data);
    } catch (error) {
      addToast(error.message || 'Unable to load model metrics.', 'error');
    } finally {
      setLoadingMetrics(false);
    }
  }, [addToast]);

  useEffect(() => {
    refreshLiveData();
    loadMetrics();
  }, [refreshLiveData, loadMetrics]);

  const handleDataChanged = useCallback(() => {
    setHistoryRefreshToken((n) => n + 1);
    refreshLiveData();
  }, [refreshLiveData]);

  return (
    <div className="app-shell">
      <Sidebar
        activePage={activePage}
        onNavigate={setActivePage}
        health={health}
        isOpen={menuOpen}
        onClose={() => setMenuOpen(false)}
      />

      <div className="main-column">
        <Header
          activePage={activePage}
          scheme={scheme}
          onSchemeChange={setScheme}
          onOpenMenu={() => setMenuOpen(true)}
        />

        <main className="page-content">
          {activePage === 'dashboard' && (
            <DashboardPage
              analytics={analytics}
              loading={loadingAnalytics}
              onNavigate={setActivePage}
            />
          )}
          {activePage === 'analyzer' && (
            <AnalyzerPage onAnalyzed={handleDataChanged} onNotify={addToast} />
          )}
          {activePage === 'performance' && (
            <ModelPerformancePage metricsData={metricsData} loading={loadingMetrics} />
          )}
          {activePage === 'history' && (
            <HistoryPage
              refreshToken={historyRefreshToken}
              onCleared={handleDataChanged}
              onNotify={addToast}
            />
          )}
          {activePage === 'about' && <AboutPage metricsData={metricsData} />}
        </main>
      </div>

      <ToastContainer toasts={toasts} onDismiss={dismissToast} />
    </div>
  );
}

export default App;
