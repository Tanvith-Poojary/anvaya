import { useEffect, useState } from 'react';
import {
  Calendar,
  CheckCircle2,
  Download,
  FileBarChart2,
  FileText,
  Printer,
  Search,
  Volume2,
  X,
} from 'lucide-react';
import { CATEGORY_LABELS } from '../i18n/translations';
import { fetchWorkReport, getVisitsExportUrl } from '../services/api';
import { speakText } from '../services/voice';
import { getCategoryAvatarClass, getInitials } from '../utils/ui';
import {
  AshaWorkerProfile,
  BeneficiaryCategory,
  SupportedLanguage,
  Visit,
  WorkReport,
} from '../types/anvaya';

interface ReportsViewProps {
  visits: Visit[];
  ashaProfile: AshaWorkerProfile;
  language: SupportedLanguage;
}

export function ReportsView({ visits, ashaProfile, language }: ReportsViewProps) {
  const [period, setPeriod] = useState<'daily' | 'weekly'>('weekly');
  const [report, setReport] = useState<WorkReport | null>(null);
  const [loadingReport, setLoadingReport] = useState(false);

  const [selectedVisit, setSelectedVisit] = useState<Visit | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [categoryFilter, setCategoryFilter] = useState<'all' | BeneficiaryCategory>('all');

  useEffect(() => {
    let active = true;
    setLoadingReport(true);
    fetchWorkReport(period)
      .then((res) => {
        if (active) setReport(res);
      })
      .catch(() => {})
      .finally(() => {
        if (active) setLoadingReport(false);
      });
    return () => {
      active = false;
    };
  }, [period, visits.length]);

  const filteredVisits = visits.filter((v) => {
    if (categoryFilter !== 'all' && v.visit_category !== categoryFilter) return false;
    const q = searchQuery.trim().toLowerCase();
    if (!q) return true;
    return (
      v.beneficiary_name.toLowerCase().includes(q) ||
      v.beneficiary_id.toLowerCase().includes(q) ||
      v.notes.toLowerCase().includes(q) ||
      v.visit_date.includes(q)
    );
  });

  function handleDownloadTextSummary() {
    if (!report) return;
    const lines = [
      `ANVAYA — ${report.period.toUpperCase()} ASHA WORK REPORT`,
      `Worker: ${ashaProfile.workerName} (${ashaProfile.ashaId})`,
      `PHC: ${ashaProfile.phcName} | Area: ${ashaProfile.villageCluster}`,
      `Period: ${report.start_date} to ${report.end_date}`,
      '',
      `Summary: ${report.narrative_summary}`,
      '',
      `Category Breakdown:`,
      `- Maternal Health: ${report.category_breakdown.maternal_health || 0}`,
      `- Child Health: ${report.category_breakdown.child_health || 0}`,
      `- Immunisation: ${report.category_breakdown.immunisation || 0}`,
      `- General Follow-up: ${report.category_breakdown.general_followup || 0}`,
      '',
      `Recorded Visits (${report.visits.length}):`,
      ...report.visits.map(
        (v, idx) =>
          `${idx + 1}. ${v.visit_date} | ${v.beneficiary_name} (${v.beneficiary_id}) | ${
            CATEGORY_LABELS[v.visit_category]
          } | ${v.notes}`
      ),
    ];
    const blob = new Blob([lines.join('\n')], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `anvaya-${report.period}-report-${report.end_date}.txt`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
      {/* Work Summary Report Generator */}
      <section className="card no-print">
        <div className="section-header" style={{ marginBottom: 14 }}>
          <div>
            <h2 className="section-title" style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <FileBarChart2 size={22} color="#0f6b63" />
              <span>ASHA Work Summary & Reports</span>
            </h2>
            <p className="section-subtitle">
              Generate daily or weekly summaries from SQLite visit and follow-up records
            </p>
          </div>
          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
            <button
              type="button"
              className={`pill-tab ${period === 'daily' ? 'active' : ''}`}
              onClick={() => setPeriod('daily')}
            >
              Daily Report
            </button>
            <button
              type="button"
              className={`pill-tab ${period === 'weekly' ? 'active' : ''}`}
              onClick={() => setPeriod('weekly')}
            >
              Weekly Report
            </button>
          </div>
        </div>

        {loadingReport && !report ? (
          <p style={{ color: 'var(--text-secondary)', margin: 0 }}>Generating summary...</p>
        ) : report ? (
          <>
            <div className="alert alert-info" style={{ marginBottom: 14 }}>
              <div style={{ flex: 1 }}>
                <strong>
                  {report.period === 'daily' ? 'Daily' : 'Weekly'} Summary ({report.start_date} to{' '}
                  {report.end_date})
                </strong>
                <div style={{ marginTop: 4 }}>{report.narrative_summary}</div>
              </div>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => speakText(report.narrative_summary, language, { enabled: true })}
              >
                <Volume2 size={15} />
                <span>Read Aloud</span>
              </button>
            </div>

            <div className="stats-grid" style={{ marginBottom: 14 }}>
              <div className="stat-card" style={{ padding: 14 }}>
                <span className="stat-label">Visits in Period</span>
                <span className="stat-value" style={{ fontSize: '1.7rem' }}>
                  {report.total_visits}
                </span>
              </div>
              <div className="stat-card" style={{ padding: 14 }}>
                <span className="stat-label">Completed Follow-ups</span>
                <span className="stat-value" style={{ fontSize: '1.7rem' }}>
                  {report.completed_followups}
                </span>
              </div>
              <div className="stat-card" style={{ padding: 14 }}>
                <span className="stat-label">Pending Follow-ups</span>
                <span className="stat-value" style={{ fontSize: '1.7rem' }}>
                  {report.pending_followups}
                </span>
              </div>
              <div className="stat-card" style={{ padding: 14 }}>
                <span className="stat-label">Overdue</span>
                <span className="stat-value" style={{ fontSize: '1.7rem', color: report.overdue_followups > 0 ? 'var(--danger)' : 'var(--navy)' }}>
                  {report.overdue_followups}
                </span>
              </div>
            </div>

            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10 }}>
              <button
                type="button"
                className="btn btn-primary btn-sm"
                onClick={handleDownloadTextSummary}
              >
                <Download size={15} />
                <span>Export Summary (.txt)</span>
              </button>
              <a
                href={getVisitsExportUrl()}
                download="anvaya-asha-register.csv"
                className="btn btn-secondary btn-sm"
                style={{ textDecoration: 'none' }}
              >
                <Download size={15} />
                <span>Export CSV Register</span>
              </a>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => window.print()}
              >
                <Printer size={15} />
                <span>Print Official Report</span>
              </button>
            </div>
          </>
        ) : null}
      </section>

      {/* Printable Official ASHA Field Register (shown when printing) */}
      <div className="print-only-register" aria-hidden="true">
        <div style={{ borderBottom: '2px solid #0b304d', paddingBottom: 10, marginBottom: 14 }}>
          <h2 style={{ margin: 0, color: '#0b304d' }}>ANVAYA — ASHA Work Report & Visit Register</h2>
          <div style={{ fontSize: '0.9rem', marginTop: 4 }}>
            <strong>ASHA Worker:</strong> {ashaProfile.workerName} ({ashaProfile.ashaId}) &nbsp;|&nbsp;
            <strong>PHC:</strong> {ashaProfile.phcName} &nbsp;|&nbsp;
            <strong>Area:</strong> {ashaProfile.villageCluster} &nbsp;|&nbsp;
            <strong>Printed:</strong> {new Date().toISOString().slice(0, 10)}
          </div>
          {report && (
            <p style={{ margin: '8px 0 0', fontSize: '0.9rem' }}>
              <strong>Summary ({report.start_date} – {report.end_date}):</strong> {report.narrative_summary}
            </p>
          )}
        </div>
        <table className="register-table">
          <thead>
            <tr>
              <th>#</th>
              <th>Visit Date</th>
              <th>Beneficiary</th>
              <th>Category</th>
              <th>Observations / IFA</th>
              <th>Follow-up</th>
              <th>Notes</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {visits.map((v, idx) => (
              <tr key={`print-${v.id}`}>
                <td>{idx + 1}</td>
                <td>{v.visit_date}</td>
                <td>
                  {v.beneficiary_name} ({v.beneficiary_id})
                </td>
                <td>{CATEGORY_LABELS[v.visit_category]}</td>
                <td>
                  {[
                    v.pregnancy_months ? `${v.pregnancy_months} mo` : '',
                    v.blood_pressure ? `BP ${v.blood_pressure}` : '',
                    v.ifa_tablets !== null ? `${v.ifa_tablets} IFA` : '',
                  ]
                    .filter(Boolean)
                    .join(' · ') || '—'}
                </td>
                <td>{v.follow_up_date || '—'}</td>
                <td>{v.notes || '—'}</td>
                <td>{v.confirmation_status}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Detailed Visit History Register */}
      <section className="no-print">
        <div className="section-header" style={{ marginBottom: 12 }}>
          <div>
            <h3 className="section-title" style={{ fontSize: '1.15rem' }}>
              Recorded Visit History ({filteredVisits.length})
            </h3>
            <p className="section-subtitle">
              Tap any visit record to view full details and spoken transcript
            </p>
          </div>
        </div>

        <div className="card" style={{ padding: 14, marginBottom: 14 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <Search size={18} color="#697d82" />
            <input
              type="search"
              className="input"
              style={{ border: 'none', padding: '6px 4px', outline: 'none' }}
              placeholder="Filter visits by beneficiary, date, or notes..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
          </div>
        </div>

        <div className="pill-tabs" role="tablist" aria-label="Visit category filter">
          {(['all', 'maternal_health', 'child_health', 'immunisation', 'general_followup'] as const).map(
            (cat) => (
              <button
                key={cat}
                type="button"
                role="tab"
                aria-selected={categoryFilter === cat}
                className={`pill-tab ${categoryFilter === cat ? 'active' : ''}`}
                onClick={() => setCategoryFilter(cat)}
              >
                {cat === 'all' ? `All (${visits.length})` : CATEGORY_LABELS[cat]}
              </button>
            )
          )}
        </div>

        {filteredVisits.length === 0 ? (
          <div className="card">
            <p style={{ margin: 0, color: 'var(--text-secondary)' }}>
              No visits match your current filter.
            </p>
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            {filteredVisits.map((v) => (
              <div
                key={v.id}
                className="card card-interactive"
                style={{
                  cursor: 'pointer',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: 8,
                }}
                onClick={() => setSelectedVisit(v)}
              >
                <div
                  style={{
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                    gap: 10,
                    flexWrap: 'wrap',
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
                    <span
                      className={`avatar-circle ${getCategoryAvatarClass(v.visit_category)}`}
                      style={{ width: 34, height: 34, fontSize: '0.78rem' }}
                    >
                      {getInitials(v.beneficiary_name)}
                    </span>
                    <strong style={{ fontSize: '1.08rem' }}>{v.beneficiary_name}</strong>
                    <span className="badge badge-teal">{CATEGORY_LABELS[v.visit_category]}</span>
                  </div>
                  <span className="badge badge-success">
                    <CheckCircle2 size={13} />
                    {v.confirmation_status}
                  </span>
                </div>

                <div
                  style={{
                    display: 'flex',
                    gap: 16,
                    flexWrap: 'wrap',
                    fontSize: '0.86rem',
                    color: 'var(--text-secondary)',
                  }}
                >
                  <span style={{ display: 'inline-flex', alignItems: 'center', gap: 5 }}>
                    <Calendar size={14} /> Visit: {v.visit_date}
                  </span>
                  <span>Follow-up: {v.follow_up_date || 'None'}</span>
                  {v.pregnancy_months && <span>Pregnancy: {v.pregnancy_months} months</span>}
                  {v.blood_pressure && <span>BP: {v.blood_pressure}</span>}
                  {v.ifa_tablets !== null && <span>IFA: {v.ifa_tablets} tablets</span>}
                  {v.danger_signs && (
                    <span className={`badge ${v.risk_level === 'high' ? 'badge-danger' : 'badge-warning'}`}>
                      {v.danger_signs}
                    </span>
                  )}
                </div>

                {v.notes && (
                  <div style={{ fontSize: '0.92rem', color: 'var(--text-main)' }}>{v.notes}</div>
                )}
              </div>
            ))}
          </div>
        )}
      </section>

      {selectedVisit && (
        <div className="modal-backdrop no-print" onClick={() => setSelectedVisit(null)}>
          <div className="modal-card" onClick={(e) => e.stopPropagation()}>
            <div className="section-header" style={{ marginBottom: 14 }}>
              <div>
                <h3 className="section-title">
                  Visit #{selectedVisit.id} — {selectedVisit.beneficiary_name}
                </h3>
                <p className="section-subtitle">
                  {CATEGORY_LABELS[selectedVisit.visit_category]} · {selectedVisit.visit_date}
                </p>
              </div>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => setSelectedVisit(null)}
              >
                <X size={16} />
              </button>
            </div>

            <div className="form-grid" style={{ marginBottom: 14 }}>
              <div className="transcript-box">
                <div className="field-label">BENEFICIARY ID</div>
                <div style={{ fontWeight: 700, marginTop: 4 }}>{selectedVisit.beneficiary_id}</div>
              </div>
              <div className="transcript-box">
                <div className="field-label">CONFIRMATION STATUS</div>
                <div style={{ fontWeight: 700, marginTop: 4 }}>{selectedVisit.confirmation_status}</div>
              </div>
              <div className="transcript-box">
                <div className="field-label">FOLLOW-UP DATE</div>
                <div style={{ fontWeight: 700, marginTop: 4 }}>
                  {selectedVisit.follow_up_date || 'Not scheduled'}
                </div>
              </div>
              <div className="transcript-box">
                <div className="field-label">OBSERVATIONS</div>
                <div style={{ fontWeight: 700, marginTop: 4 }}>
                  {[
                    selectedVisit.pregnancy_months ? `${selectedVisit.pregnancy_months} months` : '',
                    selectedVisit.blood_pressure ? `BP ${selectedVisit.blood_pressure}` : '',
                    selectedVisit.ifa_tablets !== null ? `${selectedVisit.ifa_tablets} IFA` : '',
                  ]
                    .filter(Boolean)
                    .join(' · ') || 'Standard visit'}
                </div>
              </div>
            </div>

            <div className="transcript-box" style={{ marginBottom: 12 }}>
              <div className="field-label" style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                <FileText size={14} /> NOTES
              </div>
              <div style={{ marginTop: 6 }}>{selectedVisit.notes || 'No notes.'}</div>
            </div>

            {selectedVisit.raw_transcript && (
              <div className="transcript-box">
                <div className="field-label">ORIGINAL SPOKEN TRANSCRIPT ({selectedVisit.language})</div>
                <div style={{ marginTop: 6, fontStyle: 'italic' }}>
                  "{selectedVisit.raw_transcript}"
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
