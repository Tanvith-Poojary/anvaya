import { useState } from 'react';
import { AlertCircle, CalendarClock, CalendarPlus, CheckCircle2, Clock } from 'lucide-react';
import { BUCKET_LABELS, CATEGORY_LABELS } from '../i18n/translations';
import { completeFollowUp, rescheduleFollowUp } from '../services/api';
import { getCategoryAvatarClass, getInitials } from '../utils/ui';
import { FollowUp, FollowUpBucket } from '../types/anvaya';

interface FollowUpsViewProps {
  followUps: FollowUp[];
  onDataChanged: () => Promise<void>;
}

type FilterBucket = 'all' | FollowUpBucket;

function addDaysIso(days: number): string {
  const dt = new Date();
  dt.setDate(dt.getDate() + days);
  return dt.toISOString().slice(0, 10);
}

export function FollowUpsView({ followUps, onDataChanged }: FollowUpsViewProps) {
  const [activeFilter, setActiveFilter] = useState<FilterBucket>('all');
  const [completingId, setCompletingId] = useState<number | null>(null);
  const [reschedulingId, setReschedulingId] = useState<number | null>(null);
  const [newDueDate, setNewDueDate] = useState('');
  const [savingReschedule, setSavingReschedule] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const counts = {
    all: followUps.length,
    due_today: followUps.filter((f) => f.bucket === 'due_today').length,
    upcoming: followUps.filter((f) => f.bucket === 'upcoming').length,
    overdue: followUps.filter((f) => f.bucket === 'overdue').length,
    completed: followUps.filter((f) => f.bucket === 'completed').length,
  };

  const visible =
    activeFilter === 'all'
      ? followUps
      : followUps.filter((f) => f.bucket === activeFilter);

  async function handleComplete(id: number) {
    setCompletingId(id);
    setError(null);
    try {
      await completeFollowUp(id);
      await onDataChanged();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not mark follow-up completed.');
    } finally {
      setCompletingId(null);
    }
  }

  async function handleReschedule(id: number, targetDate: string) {
    if (!targetDate) return;
    setSavingReschedule(true);
    setError(null);
    try {
      await rescheduleFollowUp(id, targetDate);
      setReschedulingId(null);
      setNewDueDate('');
      await onDataChanged();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not reschedule follow-up.');
    } finally {
      setSavingReschedule(false);
    }
  }

  const tabs: Array<{ id: FilterBucket; label: string }> = [
    { id: 'all', label: `All (${counts.all})` },
    { id: 'due_today', label: `Due Today (${counts.due_today})` },
    { id: 'upcoming', label: `Upcoming (${counts.upcoming})` },
    { id: 'overdue', label: `Overdue (${counts.overdue})` },
    { id: 'completed', label: `Completed (${counts.completed})` },
  ];

  return (
    <div>
      <div className="section-header">
        <div>
          <h2 className="section-title">Follow-ups & Reminders</h2>
          <p className="section-subtitle">
            Track, reschedule, or complete visits due today, upcoming, and overdue
          </p>
        </div>
      </div>

      {error && (
        <div className="alert alert-danger" style={{ marginBottom: 14 }}>
          {error}
        </div>
      )}

      <div className="pill-tabs" role="tablist" aria-label="Follow-up status filter">
        {tabs.map((tab) => (
          <button
            key={tab.id}
            type="button"
            role="tab"
            aria-selected={activeFilter === tab.id}
            className={`pill-tab ${activeFilter === tab.id ? 'active' : ''}`}
            onClick={() => setActiveFilter(tab.id)}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {visible.length === 0 ? (
        <div className="card">
          <p style={{ margin: 0, color: 'var(--text-secondary)' }}>
            No follow-up reminders in this category.
          </p>
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          {visible.map((item) => (
            <div
              key={item.id}
              className="card card-interactive"
              style={{
                display: 'flex',
                flexDirection: 'column',
                gap: 12,
              }}
            >
              <div
                style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  gap: 14,
                  flexWrap: 'wrap',
                }}
              >
                <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
                    <span className={`avatar-circle ${getCategoryAvatarClass(item.category)}`} style={{ width: 34, height: 34, fontSize: '0.78rem' }}>
                      {getInitials(item.beneficiary_name)}
                    </span>
                    <strong style={{ fontSize: '1.08rem' }}>{item.beneficiary_name}</strong>
                    <span
                      className={`badge ${
                        item.bucket === 'overdue'
                          ? 'badge-danger'
                          : item.bucket === 'due_today'
                            ? 'badge-warning'
                            : item.bucket === 'completed'
                              ? 'badge-success'
                              : 'badge-teal'
                      }`}
                    >
                      {item.bucket === 'overdue' && <AlertCircle size={13} />}
                      {item.bucket === 'due_today' && <Clock size={13} />}
                      {item.bucket === 'completed' && <CheckCircle2 size={13} />}
                      {BUCKET_LABELS[item.bucket]}
                    </span>
                    <span className="badge badge-neutral">
                      {CATEGORY_LABELS[item.category]}
                    </span>
                  </div>

                  <div style={{ fontSize: '0.88rem', color: 'var(--text-secondary)', display: 'flex', alignItems: 'center', gap: 6 }}>
                    <CalendarClock size={15} />
                    <span>Due date: {item.due_date}</span>
                  </div>

                  {item.reason && (
                    <div style={{ fontSize: '0.92rem', color: 'var(--text-main)' }}>
                      {item.reason}
                    </div>
                  )}
                </div>

                {item.status === 'pending' ? (
                  <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                    <button
                      type="button"
                      className="btn btn-secondary btn-sm"
                      onClick={() => {
                        if (reschedulingId === item.id) {
                          setReschedulingId(null);
                        } else {
                          setReschedulingId(item.id);
                          setNewDueDate(item.due_date);
                        }
                      }}
                    >
                      <CalendarPlus size={16} />
                      <span>Reschedule</span>
                    </button>
                    <button
                      type="button"
                      className="btn btn-primary"
                      disabled={completingId === item.id}
                      onClick={() => void handleComplete(item.id)}
                    >
                      <CheckCircle2 size={18} />
                      <span>{completingId === item.id ? 'Updating...' : 'Mark Completed'}</span>
                    </button>
                  </div>
                ) : (
                  <span className="badge badge-success">Completed</span>
                )}
              </div>

              {reschedulingId === item.id && (
                <div
                  className="transcript-box"
                  style={{
                    display: 'flex',
                    flexWrap: 'wrap',
                    alignItems: 'center',
                    gap: 10,
                  }}
                >
                  <span className="field-label">Move follow-up to:</span>
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
                    disabled={savingReschedule}
                    onClick={() => void handleReschedule(item.id, addDaysIso(1))}
                  >
                    Tomorrow
                  </button>
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
                    disabled={savingReschedule}
                    onClick={() => void handleReschedule(item.id, addDaysIso(3))}
                  >
                    +3 Days
                  </button>
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
                    disabled={savingReschedule}
                    onClick={() => void handleReschedule(item.id, addDaysIso(7))}
                  >
                    Next Week
                  </button>
                  <input
                    type="date"
                    className="input"
                    style={{ width: 'auto' }}
                    value={newDueDate}
                    onChange={(e) => setNewDueDate(e.target.value)}
                  />
                  <button
                    type="button"
                    className="btn btn-primary btn-sm"
                    disabled={!newDueDate || savingReschedule}
                    onClick={() => void handleReschedule(item.id, newDueDate)}
                  >
                    Save Date
                  </button>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
