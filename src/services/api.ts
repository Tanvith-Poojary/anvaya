import {
  Beneficiary,
  BeneficiaryCreatePayload,
  BeneficiaryDetail,
  DailyBriefing,
  DashboardStats,
  DuplicateCheckResponse,
  FollowUp,
  FollowUpBucket,
  Immunisation,
  SupportedLanguage,
  Visit,
  VisitCreatePayload,
  VisitUpdatePayload,
  VoiceParseResponse,
  WorkReport,
} from '../types/anvaya';

export class DuplicateVisitApiError extends Error {
  matchingVisits: Visit[];
  constructor(message: string, matchingVisits: Visit[]) {
    super(message);
    this.matchingVisits = matchingVisits;
  }
}

const API_BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined) || '/api';

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(init?.headers || {}),
    },
    ...init,
  });

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (body && typeof body.detail === 'string') {
        message = body.detail;
      }
    } catch {
      // ignore non-JSON body
    }
    throw new Error(message);
  }

  return res.json() as Promise<T>;
}

export async function fetchHealth(): Promise<{ status: string; app: string }> {
  return request('/health');
}

export async function fetchDashboard(): Promise<DashboardStats> {
  return request('/dashboard');
}

export async function fetchDailyBriefing(language: SupportedLanguage): Promise<DailyBriefing> {
  return request(`/dashboard/briefing?language=${encodeURIComponent(language)}`);
}

export async function fetchWorkReport(period: 'daily' | 'weekly'): Promise<WorkReport> {
  return request(`/reports/summary?period=${encodeURIComponent(period)}`);
}

export async function fetchBeneficiaries(search?: string): Promise<Beneficiary[]> {
  const params = search && search.trim() ? `?search=${encodeURIComponent(search.trim())}` : '';
  return request(`/beneficiaries${params}`);
}

export async function createBeneficiary(payload: BeneficiaryCreatePayload): Promise<Beneficiary> {
  return request('/beneficiaries', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function fetchBeneficiaryDetail(id: string): Promise<BeneficiaryDetail> {
  return request(`/beneficiaries/${encodeURIComponent(id)}`);
}

export async function completeBeneficiaryVaccine(
  beneficiaryId: string,
  vaccineId: number
): Promise<Immunisation> {
  return request(
    `/beneficiaries/${encodeURIComponent(beneficiaryId)}/vaccines/${vaccineId}/complete`,
    { method: 'POST' }
  );
}

export async function fetchVisits(beneficiaryId?: string): Promise<Visit[]> {
  const params = beneficiaryId ? `?beneficiary_id=${encodeURIComponent(beneficiaryId)}` : '';
  return request(`/visits${params}`);
}

export async function checkDuplicateVisit(payload: {
  beneficiary_id?: string | null;
  beneficiary_name: string;
  visit_date: string;
  visit_category?: string;
}): Promise<DuplicateCheckResponse> {
  return request('/visits/check-duplicate', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function createVisit(payload: VisitCreatePayload): Promise<{
  visit: Visit;
  follow_up: FollowUp | null;
  created_new_beneficiary: boolean;
}> {
  const res = await fetch(`${API_BASE}/visits`, {
    headers: { 'Content-Type': 'application/json' },
    method: 'POST',
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (res.status === 409 && body?.duplicate_detected && Array.isArray(body.matching_visits)) {
        throw new DuplicateVisitApiError(
          body.detail || 'A similar visit record already exists. Would you like to review it?',
          body.matching_visits as Visit[]
        );
      }
      if (body && typeof body.detail === 'string') {
        message = body.detail;
      }
    } catch (err) {
      if (err instanceof DuplicateVisitApiError) throw err;
    }
    throw new Error(message);
  }
  return res.json();
}

export async function updateVisit(
  visitId: number,
  payload: VisitUpdatePayload
): Promise<Visit> {
  return request(`/visits/${visitId}`, {
    method: 'PATCH',
    body: JSON.stringify(payload),
  });
}

export async function fetchFollowUps(bucket?: FollowUpBucket | 'all'): Promise<FollowUp[]> {
  const params = bucket ? `?bucket=${encodeURIComponent(bucket)}` : '';
  return request(`/followups${params}`);
}

export async function completeFollowUp(id: number): Promise<FollowUp> {
  return request(`/followups/${id}/complete`, {
    method: 'POST',
  });
}

export async function rescheduleFollowUp(id: number, due_date: string): Promise<FollowUp> {
  return request(`/followups/${id}/reschedule`, {
    method: 'POST',
    body: JSON.stringify({ due_date }),
  });
}

export async function parseVoiceTranscript(params: {
  transcript: string;
  language: SupportedLanguage;
  recognition_confidence?: number | null;
  awaiting_confirmation?: boolean;
}): Promise<VoiceParseResponse> {
  return request('/voice/parse', {
    method: 'POST',
    body: JSON.stringify(params),
  });
}

export async function transcribeVoiceAudio(
  audioBlob: Blob,
  language: SupportedLanguage
): Promise<{
  transcript: string;
  confidence: number | null;
  detected_language: string | null;
  engine: string;
}> {
  const formData = new FormData();
  const ext = audioBlob.type.includes('ogg') ? 'ogg' : 'webm';
  formData.append('audio', audioBlob, `recording.${ext}`);
  formData.append('language', language);

  const res = await fetch(`${API_BASE}/voice/transcribe`, {
    method: 'POST',
    body: formData,
  });

  if (!res.ok) {
    let message = `Transcription failed (${res.status})`;
    try {
      const body = await res.json();
      if (body && typeof body.detail === 'string') {
        message = body.detail;
      }
    } catch {
      // ignore non-JSON body
    }
    throw new Error(message);
  }

  return res.json();
}

export function getVisitsExportUrl(): string {
  return `${API_BASE}/visits/export`;
}
