import { useCallback, useEffect, useState } from 'react';
import { Lock, RefreshCw, Unlock } from 'lucide-react';
import { BeneficiariesView } from './components/BeneficiariesView';
import { DashboardView } from './components/DashboardView';
import { FollowUpsView } from './components/FollowUpsView';
import { Header } from './components/Header';
import { Navigation } from './components/Navigation';
import { ReportsView } from './components/ReportsView';
import { VoiceAssistantView } from './components/VoiceAssistantView';
import {
  fetchBeneficiaries,
  fetchDailyBriefing,
  fetchDashboard,
  fetchFollowUps,
  fetchHealth,
  fetchVisits,
} from './services/api';
import {
  AppSection,
  AshaWorkerProfile,
  Beneficiary,
  DailyBriefing,
  DashboardStats,
  FollowUp,
  SupportedLanguage,
  Visit,
} from './types/anvaya';

const DEFAULT_ASHA_PROFILE: AshaWorkerProfile = {
  workerName: 'Sunita Devi',
  ashaId: 'ASHA-KA-104',
  phcName: 'Hebbale Primary Health Centre',
  villageCluster: 'Hebbale, Kallahalli & Naganahalli',
};

const DEMO_PRIVACY_PIN = '1234';

function loadAshaProfile(): AshaWorkerProfile {
  try {
    const raw = localStorage.getItem('anvaya_asha_profile');
    if (raw) {
      const parsed = JSON.parse(raw) as Partial<AshaWorkerProfile>;
      if (parsed.workerName && parsed.phcName) {
        return { ...DEFAULT_ASHA_PROFILE, ...parsed };
      }
    }
  } catch {
    // ignore storage errors
  }
  return DEFAULT_ASHA_PROFILE;
}

export function App() {
  const [language, setLanguage] = useState<SupportedLanguage>('en-IN');
  const [activeSection, setActiveSection] = useState<AppSection>('home');
  const [speechEnabled, setSpeechEnabled] = useState(true);
  const [recordsLocked, setRecordsLocked] = useState(false);
  const [pinInput, setPinInput] = useState('');
  const [pinError, setPinError] = useState<string | null>(null);
  const [backendHealthy, setBackendHealthy] = useState<boolean | null>(null);

  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [briefing, setBriefing] = useState<DailyBriefing | null>(null);
  const [beneficiaries, setBeneficiaries] = useState<Beneficiary[]>([]);
  const [visits, setVisits] = useState<Visit[]>([]);
  const [followUps, setFollowUps] = useState<FollowUp[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [autoStartSignal, setAutoStartSignal] = useState(0);
  const [ashaProfile, setAshaProfile] = useState<AshaWorkerProfile>(loadAshaProfile);

  function handleUpdateAshaProfile(next: AshaWorkerProfile) {
    setAshaProfile(next);
    try {
      localStorage.setItem('anvaya_asha_profile', JSON.stringify(next));
    } catch {
      // ignore storage errors
    }
  }

  const loadAllData = useCallback(async () => {
    try {
      const [, dash, brief, bens, vis, fups] = await Promise.all([
        fetchHealth(),
        fetchDashboard(),
        fetchDailyBriefing(language),
        fetchBeneficiaries(),
        fetchVisits(),
        fetchFollowUps('all'),
      ]);
      setBackendHealthy(true);
      setStats(dash);
      setBriefing(brief);
      setBeneficiaries(bens);
      setVisits(vis);
      setFollowUps(fups);
      setLoadError(null);
    } catch (err) {
      setBackendHealthy(false);
      setLoadError(
        err instanceof Error
          ? err.message
          : 'Could not connect to ANVAYA backend API.'
      );
    } finally {
      setLoading(false);
    }
  }, [language]);

  useEffect(() => {
    void loadAllData();
  }, [loadAllData]);

  function handleStartVoiceFromDashboard() {
    setActiveSection('voice');
    setAutoStartSignal((n) => n + 1);
  }

  function handleToggleRecordsLock() {
    if (!recordsLocked) {
      setRecordsLocked(true);
      setPinInput('');
      setPinError(null);
      return;
    }
    if (activeSection === 'home' || activeSection === 'voice') {
      // Switch to protected area view so the PIN prompt appears cleanly
      setActiveSection('beneficiaries');
      setPinError(null);
    }
  }

  function handleUnlockWithPin(e: React.FormEvent) {
    e.preventDefault();
    if (pinInput.trim() === DEMO_PRIVACY_PIN) {
      setRecordsLocked(false);
      setPinInput('');
      setPinError(null);
    } else {
      setPinError('Incorrect PIN. Use Demo PIN 1234 to unlock records.');
    }
  }

  const isProtectedSection =
    activeSection === 'beneficiaries' ||
    activeSection === 'followups' ||
    activeSection === 'reports';

  return (
    <div className="app-shell">
      <Header
        language={language}
        onLanguageChange={setLanguage}
        speechEnabled={speechEnabled}
        onToggleSpeech={() => setSpeechEnabled((prev) => !prev)}
        recordsLocked={recordsLocked}
        onToggleRecordsLock={handleToggleRecordsLock}
        backendHealthy={backendHealthy}
      />

      <Navigation
        activeSection={activeSection}
        onSelectSection={setActiveSection}
        language={language}
        pendingFollowUpsCount={stats?.pending_follow_ups ?? 0}
      />

      <main className="main-container">
        {loadError && (
          <div className="alert alert-danger" style={{ marginBottom: 16 }}>
            <div style={{ flex: 1 }}>
              <strong>Backend connection issue:</strong> {loadError}
            </div>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => void loadAllData()}
            >
              <RefreshCw size={14} />
              <span>Retry</span>
            </button>
          </div>
        )}

        {loading && !stats ? (
          <div className="card">
            <p style={{ margin: 0, color: 'var(--text-secondary)' }}>
              Loading ANVAYA records...
            </p>
          </div>
        ) : (
          <div className="section-enter" key={activeSection}>
            {activeSection === 'home' && (
              <DashboardView
                stats={stats}
                briefing={briefing}
                followUps={followUps}
                ashaProfile={ashaProfile}
                onUpdateAshaProfile={handleUpdateAshaProfile}
                language={language}
                speechEnabled={speechEnabled}
                onStartVoice={handleStartVoiceFromDashboard}
                onNavigate={setActiveSection}
              />
            )}

            {activeSection === 'voice' && (
              <VoiceAssistantView
                language={language}
                speechEnabled={speechEnabled}
                autoStartSignal={autoStartSignal}
                onDataChanged={loadAllData}
                onNavigate={setActiveSection}
              />
            )}

            {isProtectedSection && recordsLocked ? (
              <section className="card" style={{ maxWidth: 460, margin: '24px auto' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 10 }}>
                  <Lock size={22} color="var(--primary)" />
                  <h2 className="section-title" style={{ fontSize: '1.15rem' }}>
                    Beneficiary Records Protected
                  </h2>
                </div>
                <p className="section-subtitle" style={{ marginBottom: 14 }}>
                  Beneficiary profiles, follow-ups, and work reports are locked for privacy. Enter
                  your 4-digit ASHA PIN (Demo PIN: <strong>1234</strong>) to view saved records.
                </p>
                {pinError && (
                  <div className="alert alert-danger" style={{ marginBottom: 12 }}>
                    {pinError}
                  </div>
                )}
                <form onSubmit={handleUnlockWithPin} style={{ display: 'flex', gap: 10 }}>
                  <input
                    type="password"
                    inputMode="numeric"
                    maxLength={8}
                    className="input"
                    placeholder="Enter PIN (1234)"
                    value={pinInput}
                    onChange={(e) => setPinInput(e.target.value)}
                    aria-label="Privacy PIN"
                  />
                  <button type="submit" className="btn btn-primary">
                    <Unlock size={16} />
                    <span>Unlock</span>
                  </button>
                </form>
              </section>
            ) : (
              <>
                {activeSection === 'beneficiaries' && (
                  <BeneficiariesView
                    beneficiaries={beneficiaries}
                    onDataChanged={loadAllData}
                  />
                )}

                {activeSection === 'followups' && (
                  <FollowUpsView
                    followUps={followUps}
                    onDataChanged={loadAllData}
                  />
                )}

                {activeSection === 'reports' && (
                  <ReportsView
                    visits={visits}
                    ashaProfile={ashaProfile}
                    language={language}
                  />
                )}
              </>
            )}
          </div>
        )}
      </main>
    </div>
  );
}

export default App;
