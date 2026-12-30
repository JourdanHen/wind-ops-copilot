export interface ScenarioSummary {
  event_id: number;
  subsystem_key: string;
  subsystem_name_pt: string;
  rds_pp_code: string;
  default_severity: string;
  event_label: "anomaly" | "normal";
  avoided_replacement_eur: number;
  fmea_file: string | null;
}

export interface TimelinePoint {
  step: number;
  timestamp: string;
  in_event_window: boolean;
  status_type_id: number;
  anomaly_score: number;
  is_point_anomaly: boolean;
  criticality: number;
  alarm_state: "NORMAL" | "PRE_WARNING" | "CONFIRMED_ALARM";
  sensors: Record<string, number | null>;
}

export interface ArcanaComparisonItem {
  sensor_name: string;
  description: string;
  unit: string;
  arcana_pct: number;
  raw_error_pct: number;
  observed_value: number | null;
  expected_normal_value: number | null;
  thermal_delta_vs_ambient: number | null;
  trend_per_day: number | null;
}

export interface FmeaCitation {
  doc_id: string;
  section: string;
  excerpt: string;
}

export interface WorkOrderDraft {
  rds_pp_code: string;
  maintenance_category: string;
  priority_window_hours: number;
  recommended_crew_size: number;
  estimated_repair_hours: number;
  estimated_avoided_replacement_eur: number;
  title: string;
  inspection_checklist: string[];
}

export interface CopilotDiagnosticReport {
  wind_farm: string;
  asset_id: number;
  event_id: number;
  timestamp: string;
  subsystem_key: string;
  subsystem_name_pt: string;
  rds_pp_code: string;
  severity: "NORMAL" | "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";
  criticality_score: number;
  estimated_earliness_days: number | null;
  instrumentation_valid: boolean;
  root_cause_summary: string;
  supporting_sensors: string[];
  safety_interlocks: string[];
  work_order: WorkOrderDraft;
  citations: FmeaCitation[];
}

export interface ScenarioTimelineResponse {
  meta: {
    wind_farm: string;
    event_id: number;
    asset_id: number;
    event_label: string;
    subsystem_key: string;
    event_description: string;
    event_start: string;
    event_end: string;
    total_steps: number;
    pre_fault_index: number;
  };
  thresholds: {
    anomaly_score: number;
    pre_warning_criticality: number;
    confirmed_alarm_criticality: number;
    clear_hysteresis_criticality: number;
  };
  telemetry_sensors: Record<string, string>;
  points: TimelinePoint[];
  arcana_comparison: ArcanaComparisonItem[];
  scada_quality: {
    missing_ratio: number;
    is_telemetry_reliable: boolean;
    notes: string;
  };
  report: CopilotDiagnosticReport;
}

export interface BenchmarkModelEntry {
  summary: {
    coverage: number;
    accuracy: number;
    reliability: number;
    earliness: number;
    care_score: number;
    median_lead_time_days: number | null;
  };
  detected_anomalies: string;
  false_alarm_events: string;
  total_runtime_seconds: number;
}

export interface BenchmarkResponse {
  dataset: string;
  wind_farm: string;
  models: Record<string, BenchmarkModelEntry>;
}
