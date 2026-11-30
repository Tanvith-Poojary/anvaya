import { FormEvent, useState } from 'react';
import {
  AlertCircle,
  Building2,
  CalendarCheck,
  CalendarClock,
  CheckCircle2,
  ClipboardCheck,
  Edit3,
  FileBarChart2,
  Mic,
  Users,
  Volume2,
  X,
} from 'lucide-react';
import { BUCKET_LABELS, CATEGORY_LABELS, UI_TRANSLATIONS } from '../i18n/translations';
import { speakText } from '../services/voice';
import { getCategoryAvatarClass, getInitials } from '../utils/ui';
import {
  AppSection,
  AshaWorkerProfile,
  DailyBriefing,
  DashboardStats,
  FollowUp,
  SupportedLanguage,
} from '../types/anvaya';

interface DashboardViewProps {
  stats: DashboardStats | null;
  briefing: DailyBriefing | null;
  followUps: FollowUp[];
  ashaProfile: AshaWorkerProfile;
  onUpdateAshaProfile: (profile: AshaWorkerProfile) => void;
  language: SupportedLanguage;
  speechEnabled: boolean;
  onStartVoice: () => void;
  onNavigate: (section: AppSection) => void;
}

export function DashboardView({
  stats,
  briefing,
  followUps,
  ashaProfile,
  onUpdateAshaProfile,
  language,
  speechEnabled,
  onStartVoice,
  onNavigate,
}: DashboardViewProps) {
  const copy = UI_TRANSLATIONS[language];
  const [editingProfile, setEditingProfile] = useState(false);
  const [draftProfile, setDraftProfile] = useState<AshaWorkerProfile>(ashaProfile);

  const urgentFollowUps = followUps
    .filter((f) => f.status === 'pending')
    .slice(0, 4);

  function handleSaveProfile(e: FormEvent) {
    e.preventDefault();
    if (!draftProfile.workerName.trim() || !draftProfile.phcName.trim()) return;
    onUpdateAshaProfile({
      workerName: draftProfile.workerName.trim(),
      ashaId: draftProfile.ashaId.trim() || 'ASHA-KA-104',
      phcName: draftProfile.phcName.trim(),
      villageCluster: draftProfile.villageCluster.trim() || 'Field Area',
    });
    setEditingProfile(false);
  }

  function handlePlayBriefing() {
    if (!briefing?.spoken_briefing) return;
    speakText(briefing.spoken_briefing, language, { enabled: true });
  }

  return (
    <div>
      {/* ASHA Worker & PHC Field Context Strip */}
      <section className="worker-strip" aria-label="ASHA worker profile">
        <div style={{ display: 'flex', alignItems: 'center', gap: 12, flexWrap: 'wrap' }}>
          <div className="avatar-circle avatar-teal" aria-hidden="true">
            {getInitials(ashaProfile.workerName)}
          </div>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
              <span style={{ fontWeight: 800, color: 'var(--navy)', fontSize: '1rem' }}>
                {briefing ? briefing.greeting : 'Namaste!'} {ashaProfile.workerName}
              </span>
              <span className="badge badge-neutral">{ashaProfile.ashaId}</span>
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: '0.84rem', color: 'var(--text-secondary)', marginTop: 2 }}>
              <Building2 size={14} />
              <span>{ashaProfile.phcName} · {ashaProfile.villageCluster}</span>
            </div>
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={() => onNavigate('reports')}
          >
            <FileBarChart2 size={15} />
            <span>View Reports</span>
          </button>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={() => {
              setDraftProfile(ashaProfile);
              setEditingProfile(true);
            }}
          >
            <Edit3 size={14} />
            <span>Edit Worker</span>
          </button>
        </div>
      </section>

      {/* ANVAYA Daily Companion Briefing Card */}
      <section className="briefing-card" aria-label="ANVAYA Daily Companion">
        <div
          style={{
            display: 'flex',
            flexWrap: 'wrap',
            alignItems: 'flex-start',
            justifyContent: 'space-between',
            gap: 16,
          }}
        >
          <div style={{ maxWidth: 660 }}>
            <div
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: 6,
                fontSize: '0.76rem',
                fontWeight: 700,
                letterSpacing: '0.04em',
                textTransform: 'uppercase',
                background: 'rgba(255, 255, 255, 0.16)',
                padding: '4px 11px',
                borderRadius: 999,
                marginBottom: 10,
              }}
            >
              ANVAYA Daily Companion · {briefing?.today_date || stats?.today_date || 'Today'}
            </div>
            <h2 style={{ margin: '0 0 8px', fontSize: '1.45rem', fontWeight: 800 }}>
              {briefing?.spoken_briefing || copy.voiceHeroTitle}
            </h2>
            <p style={{ margin: 0, opacity: 0.9, fontSize: '0.93rem' }}>
              {copy.voiceHeroSubtitle}
            </p>
          </div>

          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10 }}>
            <button
              type="button"
              className="btn btn-white"
              onClick={handlePlayBriefing}
              disabled={!briefing}
              title={speechEnabled ? 'Play spoken daily briefing' : 'Play briefing audio'}
            >
              <Volume2 size={18} />
              <span>Play Briefing</span>
            </button>
            <button
              type="button"
              className="btn btn-white"
              style={{ background: '#e4f3ef' }}
              onClick={onStartVoice}
            >
              <Mic size={19} />
              <span>{copy.tapToSpeak}</span>
            </button>
          </div>
        </div>

        <div className="briefing-metrics">
          <div className="briefing-stat">
            <div className="briefing-stat-val">{briefing ? briefing.planned_today_count : '—'}</div>
            <div className="briefing-stat-label">Planned Today</div>
          </div>
          <div className="briefing-stat">
            <div className="briefing-stat-val">{briefing ? briefing.pending_followups_count : '—'}</div>
            <div className="briefing-stat-label">Pending Follow-ups</div>
          </div>
          <div className="briefing-stat">
            <div className="briefing-stat-val">{briefing ? briefing.overdue_count : '—'}</div>
            <div className="briefing-stat-label">Overdue Reminders</div>
          </div>
          <div className="briefing-stat">
            <div className="briefing-stat-val">{briefing ? briefing.recently_completed_count : '—'}</div>
            <div className="briefing-stat-label">Recent Visits Logged</div>
          </div>
        </div>
      </section>

      {/* Clean 4-Metric Overview (aggregate counts only; no sensitive details exposed) */}
      <section className="stats-grid" aria-label="Summary metrics">
        <div className="stat-card">
          <div className="stat-top">
            <span className="stat-label">{copy.stats.totalBeneficiaries}</span>
            <span className="stat-icon-box" style={{ background: 'var(--primary-soft)', color: 'var(--primary-dark)' }}>
              <Users size={18} />
            </span>
          </div>
          <div className="stat-value">{stats ? stats.total_beneficiaries : '—'}</div>
          <div className="stat-meta">Registered households</div>
        </div>

        <div className="stat-card">
          <div className="stat-top">
            <span className="stat-label">{copy.stats.visitsToday}</span>
            <span className="stat-icon-box" style={{ background: 'var(--success-soft)', color: 'var(--success)' }}>
              <ClipboardCheck size={18} />
            </span>
          </div>
          <div className="stat-value">{stats ? stats.visits_today : '—'}</div>
          <div className="stat-meta">Confirmed today</div>
        </div>

        <div className="stat-card">
          <div className="stat-top">
            <span className="stat-label">{copy.stats.upcomingFollowups}</span>
            <span className="stat-icon-box" style={{ background: 'var(--sky-soft)', color: 'var(--sky)' }}>
              <CalendarCheck size={18} />
            </span>
          </div>
          <div className="stat-value">{stats ? stats.upcoming_follow_ups : '—'}</div>
          <div className="stat-meta">Scheduled ahead</div>
        </div>

        <div className="stat-card">
          <div className="stat-top">
            <span className="stat-label">{copy.stats.pendingFollowups}</span>
            <span className="stat-icon-box" style={{ background: 'var(--warning-soft)', color: 'var(--warning)' }}>
              <CalendarClock size={18} />
            </span>
          </div>
          <div className="stat-value">{stats ? stats.pending_follow_ups : '—'}</div>
          <div className="stat-meta">Action needed</div>
        </div>
      </section>

      {/* Daily Tasks & Voice Prompts */}
      <div className="cards-grid">
        <div className="card">
          <div className="section-header" style={{ marginBottom: 12 }}>
            <div>
              <h3 className="section-title" style={{ fontSize: '1.1rem' }}>
                Today's & Overdue Tasks
              </h3>
              <p className="section-subtitle">
                Due today, overdue, or coming up soon
              </p>
            </div>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => onNavigate('followups')}
            >
              Open Follow-ups
            </button>
          </div>

          {urgentFollowUps.length === 0 ? (
            <p style={{ color: 'var(--text-secondary)', margin: 0 }}>
              No pending follow-ups right now.
            </p>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              {urgentFollowUps.map((item) => (
                <div
                  key={item.id}
                  style={{
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                    gap: 10,
                    padding: '10px 12px',
                    borderRadius: 10,
                    background: 'var(--bg-page)',
                    border: '1px solid var(--border)',
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                    <span className={`avatar-circle ${getCategoryAvatarClass(item.category)}`} style={{ width: 34, height: 34, fontSize: '0.78rem' }}>
                      {getInitials(item.beneficiary_name)}
                    </span>
                    <div>
                      <div style={{ fontWeight: 700 }}>{item.beneficiary_name}</div>
                      <div style={{ fontSize: '0.84rem', color: 'var(--text-secondary)' }}>
                        {CATEGORY_LABELS[item.category]} · {item.due_date}
                      </div>
                    </div>
                  </div>
                  <span
                    className={`badge ${
                      item.bucket === 'overdue'
                        ? 'badge-danger'
                        : item.bucket === 'due_today'
                          ? 'badge-warning'
                          : 'badge-teal'
                    }`}
                  >
                    {item.bucket === 'overdue' && <AlertCircle size={13} />}
                    {BUCKET_LABELS[item.bucket]}
                  </span>
                </div>
              ))}
            </div>
          )}

          {briefing && briefing.recently_completed.length > 0 && (
            <div style={{ marginTop: 16, paddingTop: 12, borderTop: '1px solid var(--border)' }}>
              <div className="field-label" style={{ marginBottom: 8 }}>RECENTLY LOGGED VISITS</div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                {briefing.recently_completed.slice(0, 3).map((v) => (
                  <div
                    key={v.id}
                    style={{
                      display: 'flex',
                      justifyContent: 'space-between',
                      fontSize: '0.86rem',
                      color: 'var(--text-secondary)',
                    }}
                  >
                    <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                      <CheckCircle2 size={14} color="#067647" />
                      <strong>{v.beneficiary_name}</strong> ({CATEGORY_LABELS[v.visit_category]})
                    </span>
                    <span>{v.visit_date}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        <div className="card">
          <div className="section-header" style={{ marginBottom: 12 }}>
            <div>
              <h3 className="section-title" style={{ fontSize: '1.1rem' }}>
                Ask ANVAYA by Voice
              </h3>
              <p className="section-subtitle">
                Manage visits, follow-ups, and reports naturally
              </p>
            </div>
            <button
              type="button"
              className="btn btn-primary btn-sm"
              onClick={onStartVoice}
            >
              <Mic size={15} />
              Open Mic
            </button>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
            <div className="example-chip">
              "I visited Lakshmi today. She is seven months pregnant and needs a check-up on Friday."
            </div>
            <div className="example-chip">
              "Lakshmi ge next Friday checkup ide, reminder haaku."
            </div>
            <div className="example-chip">"Who needs a follow-up tomorrow?"</div>
            <div className="example-chip">"Generate my weekly report."</div>
            <div className="example-chip">"Mark Meena's follow-up as completed."</div>
          </div>
        </div>
      </div>

      {/* Edit ASHA Worker Modal */}
      {editingProfile && (
        <div className="modal-backdrop" onClick={() => setEditingProfile(false)}>
          <div className="modal-card" onClick={(e) => e.stopPropagation()}>
            <div className="section-header" style={{ marginBottom: 14 }}>
              <h3 className="section-title">ASHA Worker & PHC Details</h3>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => setEditingProfile(false)}
              >
                <X size={16} />
              </button>
            </div>
            <form onSubmit={handleSaveProfile} style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              <div className="form-grid">
                <div className="field-group">
                  <label className="field-label">ASHA Worker Name *</label>
                  <input
                    required
                    className="input"
                    value={draftProfile.workerName}
                    onChange={(e) =>
                      setDraftProfile({ ...draftProfile, workerName: e.target.value })
                    }
                  />
                </div>
                <div className="field-group">
                  <label className="field-label">ASHA ID</label>
                  <input
                    className="input"
                    value={draftProfile.ashaId}
                    onChange={(e) =>
                      setDraftProfile({ ...draftProfile, ashaId: e.target.value })
                    }
                  />
                </div>
                <div className="field-group">
                  <label className="field-label">Primary Health Centre (PHC) *</label>
                  <input
                    required
                    className="input"
                    value={draftProfile.phcName}
                    onChange={(e) =>
                      setDraftProfile({ ...draftProfile, phcName: e.target.value })
                    }
                  />
                </div>
                <div className="field-group">
                  <label className="field-label">Covered Villages</label>
                  <input
                    className="input"
                    value={draftProfile.villageCluster}
                    onChange={(e) =>
                      setDraftProfile({ ...draftProfile, villageCluster: e.target.value })
                    }
                  />
                </div>
              </div>
              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10 }}>
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => setEditingProfile(false)}
                >
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary">
                  Save Profile
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
