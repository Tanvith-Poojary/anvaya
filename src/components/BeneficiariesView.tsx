import { FormEvent, useState } from 'react';
import { CalendarClock, CheckCircle2, MapPin, Plus, Search, ShieldCheck, User, X } from 'lucide-react';
import { CATEGORY_LABELS } from '../i18n/translations';
import {
  completeBeneficiaryVaccine,
  createBeneficiary,
  fetchBeneficiaryDetail,
} from '../services/api';
import { getCategoryAvatarClass, getInitials } from '../utils/ui';
import {
  Beneficiary,
  BeneficiaryCategory,
  BeneficiaryDetail,
} from '../types/anvaya';

interface BeneficiariesViewProps {
  beneficiaries: Beneficiary[];
  onDataChanged: () => Promise<void>;
}

export function BeneficiariesView({
  beneficiaries,
  onDataChanged,
}: BeneficiariesViewProps) {
  const [searchQuery, setSearchQuery] = useState('');
  const [categoryFilter, setCategoryFilter] = useState<'all' | BeneficiaryCategory>('all');
  const [selectedDetail, setSelectedDetail] = useState<BeneficiaryDetail | null>(null);
  const [loadingDetail, setLoadingDetail] = useState(false);
  const [markingVaccineId, setMarkingVaccineId] = useState<number | null>(null);
  const [showAddModal, setShowAddModal] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // New beneficiary form state
  const [name, setName] = useState('');
  const [age, setAge] = useState('');
  const [village, setVillage] = useState('');
  const [category, setCategory] = useState<BeneficiaryCategory>('maternal_health');
  const [pregnancyMonths, setPregnancyMonths] = useState('');
  const [notes, setNotes] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const filtered = beneficiaries.filter((b) => {
    if (categoryFilter !== 'all' && b.category !== categoryFilter) return false;
    const q = searchQuery.trim().toLowerCase();
    if (!q) return true;
    return (
      b.name.toLowerCase().includes(q) ||
      b.id.toLowerCase().includes(q) ||
      b.village.toLowerCase().includes(q) ||
      CATEGORY_LABELS[b.category].toLowerCase().includes(q)
    );
  });

  async function openProfile(id: string) {
    setLoadingDetail(true);
    setError(null);
    try {
      const detail = await fetchBeneficiaryDetail(id);
      setSelectedDetail(detail);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not load beneficiary profile.');
    } finally {
      setLoadingDetail(false);
    }
  }

  async function handleCompleteVaccine(beneficiaryId: string, vaccineId: number) {
    setMarkingVaccineId(vaccineId);
    setError(null);
    try {
      await completeBeneficiaryVaccine(beneficiaryId, vaccineId);
      const updated = await fetchBeneficiaryDetail(beneficiaryId);
      setSelectedDetail(updated);
      await onDataChanged();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not update vaccine status.');
    } finally {
      setMarkingVaccineId(null);
    }
  }

  async function handleAddSubmit(e: FormEvent) {
    e.preventDefault();
    if (!name.trim()) return;
    setSubmitting(true);
    setError(null);
    try {
      await createBeneficiary({
        name: name.trim(),
        age: age.trim() ? Number(age.trim()) : null,
        village: village.trim() || 'Hebbale',
        category,
        pregnancy_months:
          category === 'maternal_health' && pregnancyMonths.trim()
            ? Number(pregnancyMonths.trim())
            : null,
        notes: notes.trim(),
      });
      setShowAddModal(false);
      setName('');
      setAge('');
      setVillage('');
      setCategory('maternal_health');
      setPregnancyMonths('');
      setNotes('');
      await onDataChanged();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not add beneficiary.');
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div>
      <div className="section-header">
        <div>
          <h2 className="section-title">Beneficiaries</h2>
          <p className="section-subtitle">
            Search profiles, inspect visit records, or register a demo beneficiary
          </p>
        </div>
        <button
          type="button"
          className="btn btn-primary"
          onClick={() => setShowAddModal(true)}
        >
          <Plus size={18} />
          <span>Add Demo Beneficiary</span>
        </button>
      </div>

      {error && (
        <div className="alert alert-danger" style={{ marginBottom: 14 }}>
          {error}
        </div>
      )}

      {/* Search bar & Category Filters */}
      <div className="card" style={{ padding: 14, marginBottom: 14 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <Search size={18} color="#6c7f7a" />
          <input
            type="search"
            className="input"
            style={{ border: 'none', padding: '6px 4px', outline: 'none' }}
            placeholder="Search by name, ID, village, or category..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
          />
        </div>
      </div>

      <div className="pill-tabs" role="tablist" aria-label="Beneficiary category filter">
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
              {cat === 'all' ? `All (${beneficiaries.length})` : CATEGORY_LABELS[cat]}
            </button>
          )
        )}
      </div>

      {filtered.length === 0 ? (
        <div className="card">
          <p style={{ margin: 0, color: 'var(--text-secondary)' }}>
            No beneficiaries match "{searchQuery}".
          </p>
        </div>
      ) : (
        <div className="cards-grid">
          {filtered.map((b) => (
            <div key={b.id} className="card card-interactive" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 8 }}>
                <div style={{ display: 'flex', alignItems: 'flex-start', gap: 12 }}>
                  <div className={`avatar-circle ${getCategoryAvatarClass(b.category)}`} aria-hidden="true">
                    {getInitials(b.name)}
                  </div>
                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                      <h3 style={{ margin: 0, fontSize: '1.1rem' }}>{b.name}</h3>
                      <span className="badge badge-neutral">{b.id}</span>
                    </div>
                    <div style={{ fontSize: '0.86rem', color: 'var(--text-secondary)', marginTop: 4, display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
                      {b.age !== null && (
                        <span style={{ display: 'inline-flex', alignItems: 'center', gap: 4 }}>
                          <User size={14} /> Age {b.age}
                        </span>
                      )}
                      {b.village && (
                        <span style={{ display: 'inline-flex', alignItems: 'center', gap: 4 }}>
                          <MapPin size={14} /> {b.village}
                        </span>
                      )}
                    </div>
                  </div>
                </div>
                <span className="badge badge-teal">{CATEGORY_LABELS[b.category]}</span>
              </div>

              {b.pregnancy_months && (
                <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
                  <span style={{ fontSize: '0.88rem', fontWeight: 600, color: 'var(--primary-dark)' }}>
                    Pregnancy: {b.pregnancy_months} months
                  </span>
                  {b.pregnancy_months >= 8 ? (
                    <span className="badge badge-warning">High-Priority ANC</span>
                  ) : b.pregnancy_months >= 7 ? (
                    <span className="badge badge-teal">3rd Trimester</span>
                  ) : null}
                </div>
              )}

              {b.notes && (
                <p style={{ margin: 0, fontSize: '0.88rem', color: 'var(--text-secondary)' }}>
                  {b.notes}
                </p>
              )}

              <div
                style={{
                  marginTop: 'auto',
                  paddingTop: 10,
                  borderTop: '1px solid var(--border)',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  gap: 8,
                }}
              >
                <span style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', display: 'inline-flex', alignItems: 'center', gap: 5 }}>
                  <CalendarClock size={14} />
                  Next: {b.next_follow_up_date || 'None'}
                </span>
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  disabled={loadingDetail}
                  onClick={() => void openProfile(b.id)}
                >
                  View Profile
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Profile Detail Modal */}
      {selectedDetail && (
        <div className="modal-backdrop" onClick={() => setSelectedDetail(null)}>
          <div className="modal-card" onClick={(e) => e.stopPropagation()}>
            <div className="section-header" style={{ marginBottom: 14 }}>
              <div>
                <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                  <h3 className="section-title">{selectedDetail.name}</h3>
                  <span className="badge badge-neutral">{selectedDetail.id}</span>
                </div>
                <p className="section-subtitle">
                  {CATEGORY_LABELS[selectedDetail.category]}
                  {selectedDetail.village ? ` · ${selectedDetail.village}` : ''}
                  {selectedDetail.age !== null ? ` · Age ${selectedDetail.age}` : ''}
                </p>
              </div>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => setSelectedDetail(null)}
                aria-label="Close profile"
              >
                <X size={16} />
              </button>
            </div>

            {selectedDetail.pregnancy_months && (
              <div className="alert alert-info" style={{ marginBottom: 14 }}>
                Pregnancy duration: <strong>{selectedDetail.pregnancy_months} months</strong>
              </div>
            )}

            {selectedDetail.notes && (
              <p style={{ marginTop: 0, color: 'var(--text-secondary)' }}>{selectedDetail.notes}</p>
            )}

            <h4 style={{ marginBottom: 8 }}>Associated Visits ({selectedDetail.visits.length})</h4>
            {selectedDetail.visits.length === 0 ? (
              <p style={{ color: 'var(--text-muted)', fontSize: '0.9rem' }}>No visits recorded yet.</p>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 8, marginBottom: 16 }}>
                {selectedDetail.visits.map((v) => (
                  <div key={v.id} className="transcript-box">
                    <div style={{ display: 'flex', justifyContent: 'space-between', gap: 8 }}>
                      <strong>{v.visit_date}</strong>
                      <span className="badge badge-success">{v.confirmation_status}</span>
                    </div>
                    <div style={{ fontSize: '0.88rem', marginTop: 4 }}>{v.notes}</div>
                    {v.follow_up_date && (
                      <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', marginTop: 4 }}>
                        Follow-up: {v.follow_up_date}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}

            <h4 style={{ marginBottom: 8 }}>Follow-ups ({selectedDetail.follow_ups.length})</h4>
            {selectedDetail.follow_ups.length === 0 ? (
              <p style={{ color: 'var(--text-muted)', fontSize: '0.9rem', marginBottom: 14 }}>
                No follow-ups recorded.
              </p>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 8, marginBottom: 16 }}>
                {selectedDetail.follow_ups.map((f) => (
                  <div key={f.id} className="transcript-box">
                    <div style={{ display: 'flex', justifyContent: 'space-between', gap: 8 }}>
                      <strong>Due: {f.due_date}</strong>
                      <span className="badge badge-teal">{f.status}</span>
                    </div>
                    <div style={{ fontSize: '0.88rem', marginTop: 4 }}>{f.reason}</div>
                  </div>
                ))}
              </div>
            )}

            <h4 style={{ marginBottom: 8, display: 'flex', alignItems: 'center', gap: 6 }}>
              <ShieldCheck size={17} color="#4f3b64" />
              <span>Immunisation Schedule ({selectedDetail.immunisations.length})</span>
            </h4>
            {selectedDetail.immunisations.length === 0 ? (
              <p style={{ color: 'var(--text-muted)', fontSize: '0.9rem', marginBottom: 0 }}>
                No vaccine schedule entries for this category.
              </p>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                {selectedDetail.immunisations.map((im) => (
                  <div
                    key={im.id}
                    className="transcript-box"
                    style={{
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                      gap: 10,
                      flexWrap: 'wrap',
                    }}
                  >
                    <div>
                      <div style={{ fontWeight: 700 }}>{im.vaccine_name}</div>
                      <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)' }}>
                        Recommended: {im.recommended_age}
                        {im.administered_date
                          ? ` · Given on ${im.administered_date}`
                          : im.due_date
                            ? ` · Due ${im.due_date}`
                            : ''}
                      </div>
                    </div>
                    {im.status === 'completed' ? (
                      <span className="badge badge-success">
                        <CheckCircle2 size={13} /> Given
                      </span>
                    ) : (
                      <button
                        type="button"
                        className="btn btn-primary btn-sm"
                        disabled={markingVaccineId === im.id}
                        onClick={() => void handleCompleteVaccine(selectedDetail.id, im.id)}
                      >
                        {markingVaccineId === im.id ? 'Saving...' : 'Mark Given'}
                      </button>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Add Demo Beneficiary Modal */}
      {showAddModal && (
        <div className="modal-backdrop" onClick={() => setShowAddModal(false)}>
          <div className="modal-card" onClick={(e) => e.stopPropagation()}>
            <div className="section-header" style={{ marginBottom: 14 }}>
              <h3 className="section-title">Add Demo Beneficiary</h3>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => setShowAddModal(false)}
              >
                <X size={16} />
              </button>
            </div>

            <form onSubmit={(e) => void handleAddSubmit(e)} style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
              <div className="form-grid">
                <div className="field-group">
                  <label className="field-label">Full Name *</label>
                  <input
                    required
                    className="input"
                    placeholder="e.g., Kavya"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                  />
                </div>

                <div className="field-group">
                  <label className="field-label">Age</label>
                  <input
                    type="number"
                    min={0}
                    max={120}
                    className="input"
                    placeholder="e.g., 25"
                    value={age}
                    onChange={(e) => setAge(e.target.value)}
                  />
                </div>

                <div className="field-group">
                  <label className="field-label">Village / Area</label>
                  <input
                    className="input"
                    placeholder="e.g., Hebbale"
                    value={village}
                    onChange={(e) => setVillage(e.target.value)}
                  />
                </div>

                <div className="field-group">
                  <label className="field-label">Category</label>
                  <select
                    className="select"
                    value={category}
                    onChange={(e) => setCategory(e.target.value as BeneficiaryCategory)}
                  >
                    {Object.entries(CATEGORY_LABELS).map(([k, v]) => (
                      <option key={k} value={k}>
                        {v}
                      </option>
                    ))}
                  </select>
                </div>

                {category === 'maternal_health' && (
                  <div className="field-group">
                    <label className="field-label">Pregnancy Months (Optional)</label>
                    <input
                      type="number"
                      min={1}
                      max={10}
                      className="input"
                      placeholder="1 - 9"
                      value={pregnancyMonths}
                      onChange={(e) => setPregnancyMonths(e.target.value)}
                    />
                  </div>
                )}
              </div>

              <div className="field-group">
                <label className="field-label">Notes</label>
                <textarea
                  className="textarea"
                  rows={2}
                  placeholder="Optional health or household notes..."
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                />
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10 }}>
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => setShowAddModal(false)}
                >
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary" disabled={submitting}>
                  {submitting ? 'Saving...' : 'Create Beneficiary'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
