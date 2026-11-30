export type SupportedLanguage =
  | 'en-IN'
  | 'kn-IN'
  | 'hi-IN'
  | 'ta-IN'
  | 'te-IN'
  | 'ml-IN'
  | 'mr-IN'
  | 'gu-IN'
  | 'bn-IN'
  | 'pa-IN'
  | 'or-IN'
  | 'as-IN'
  | 'ur-IN';

export type AppSection =
  | 'home'
  | 'voice'
  | 'beneficiaries'
  | 'followups'
  | 'reports';

export type BeneficiaryCategory =
  | 'maternal_health'
  | 'child_health'
  | 'immunisation'
  | 'general_followup';

export interface Beneficiary {
  id: string;
  name: string;
  age: number | null;
  village: string;
  category: BeneficiaryCategory;
  pregnancy_months: number | null;
  notes: string;
  next_follow_up_date: string | null;
  created_at: string;
}

export interface Visit {
  id: number;
  beneficiary_id: string;
  beneficiary_name: string;
  visit_date: string;
  visit_category: BeneficiaryCategory;
  pregnancy_months: number | null;
  blood_pressure: string | null;
  ifa_tablets: number | null;
  danger_signs: string;
  risk_level: 'normal' | 'attention' | 'high';
  notes: string;
  follow_up_date: string | null;
  confirmation_status: string;
  raw_transcript: string;
  language: string;
  created_at: string;
}

export interface Immunisation {
  id: number;
  beneficiary_id: string;
  vaccine_name: string;
  recommended_age: string;
  status: 'completed' | 'due' | 'upcoming';
  administered_date: string | null;
  due_date: string | null;
  notes: string;
  created_at: string;
}

export type FollowUpBucket = 'due_today' | 'upcoming' | 'overdue' | 'completed';

export interface FollowUp {
  id: number;
  beneficiary_id: string;
  beneficiary_name: string;
  visit_id: number | null;
  due_date: string;
  reason: string;
  category: BeneficiaryCategory;
  status: 'pending' | 'completed';
  bucket: FollowUpBucket;
  completed_at: string | null;
  created_at: string;
}

export interface BeneficiaryDetail extends Beneficiary {
  visits: Visit[];
  follow_ups: FollowUp[];
  immunisations: Immunisation[];
}

export interface DashboardStats {
  total_beneficiaries: number;
  visits_today: number;
  upcoming_follow_ups: number;
  pending_follow_ups: number;
  due_today_follow_ups: number;
  overdue_follow_ups: number;
  today_date: string;
}

export interface ParsedVisitDraft {
  beneficiary_id: string | null;
  beneficiary_name: string | null;
  beneficiary_exists: boolean;
  visit_date: string | null;
  visit_date_label: string | null;
  visit_category: BeneficiaryCategory;
  pregnancy_months: number | null;
  blood_pressure: string | null;
  ifa_tablets: number | null;
  danger_signs: string;
  risk_level: 'normal' | 'attention' | 'high';
  follow_up_date: string | null;
  follow_up_label: string | null;
  notes: string;
}

export interface VoiceParseResponse {
  intent: string;
  transcript: string;
  language: string;
  confidence_warning: boolean;
  mixed_language_detected: boolean;
  clarification_needed: boolean;
  missing_fields: string[];
  clarification_prompt: string | null;
  confirmation_required: boolean;
  spoken_reply: string;
  visit_draft: ParsedVisitDraft | null;
  query_result: Record<string, unknown> | null;
  guidance_examples: string[];
}

export interface VisitCreatePayload {
  beneficiary_id?: string | null;
  beneficiary_name: string;
  visit_date: string;
  visit_category: BeneficiaryCategory;
  pregnancy_months?: number | null;
  blood_pressure?: string | null;
  ifa_tablets?: number | null;
  danger_signs?: string;
  risk_level?: 'normal' | 'attention' | 'high';
  notes: string;
  follow_up_date?: string | null;
  follow_up_reason?: string | null;
  confirmed: boolean;
  allow_duplicate?: boolean;
  create_new_beneficiary?: boolean;
  new_beneficiary_village?: string;
  new_beneficiary_age?: number | null;
  raw_transcript?: string;
  language?: string;
}

export interface BeneficiaryCreatePayload {
  name: string;
  age?: number | null;
  village: string;
  category: BeneficiaryCategory;
  pregnancy_months?: number | null;
  notes: string;
  next_follow_up_date?: string | null;
}

export interface AshaWorkerProfile {
  workerName: string;
  ashaId: string;
  phcName: string;
  villageCluster: string;
}

export interface DuplicateCheckResponse {
  has_duplicate: boolean;
  message: string;
  matching_visits: Visit[];
}

export interface DailyBriefing {
  greeting: string;
  today_date: string;
  planned_today_count: number;
  pending_followups_count: number;
  overdue_count: number;
  recently_completed_count: number;
  spoken_briefing: string;
  planned_today: FollowUp[];
  overdue_reminders: FollowUp[];
  recently_completed: Visit[];
}

export interface WorkReport {
  period: 'daily' | 'weekly';
  start_date: string;
  end_date: string;
  total_visits: number;
  completed_followups: number;
  pending_followups: number;
  overdue_followups: number;
  category_breakdown: Record<string, number>;
  narrative_summary: string;
  visits: Visit[];
  pending_items: FollowUp[];
}

export interface VisitUpdatePayload {
  confirmed: boolean;
  visit_date?: string;
  visit_category?: BeneficiaryCategory;
  pregnancy_months?: number | null;
  blood_pressure?: string | null;
  ifa_tablets?: number | null;
  danger_signs?: string;
  risk_level?: 'normal' | 'attention' | 'high';
  notes?: string;
  follow_up_date?: string | null;
}
