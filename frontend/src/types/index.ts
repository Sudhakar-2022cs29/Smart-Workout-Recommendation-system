export type FitnessGoal =
  | "endurance"
  | "fat_loss"
  | "general_fitness"
  | "mobility"
  | "muscle_gain";

export type ExperienceLevel = "beginner" | "intermediate" | "advanced";

export type InjuryConstraint = "none" | "knee_pain" | "back_pain" | "shoulder_injury";

export type ActivityLevel =
  | "sedentary"
  | "light"
  | "moderate"
  | "active"
  | "very_active";

export type Gender = "male" | "female" | "other" | "prefer_not_to_say";

export interface UserPublic {
  id: string;
  email: string;
  full_name: string;
  created_at?: string | null;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: UserPublic;
}

export interface RecommenderInput {
  age: number;
  fitness_goal: FitnessGoal;
  experience_level: ExperienceLevel;
  injury_constraint: InjuryConstraint;
  height_cm?: number | null;
  weight_kg?: number | null;
  workout_duration_min: number;
  workout_frequency_per_week: number;
}

export interface ProfilePayload extends RecommenderInput {
  gender?: Gender | null;
  activity_level: ActivityLevel;
  medical_condition?: string | null;
}

export interface ProfilePublic extends ProfilePayload {
  id?: string | null;
  bmi: number;
  bmi_category: string;
  updated_at?: string | null;
}

export interface BmiInfo {
  value: number | null;
  category: string | null;
}

export interface CategoryScore {
  category: string;
  label: string;
  score: number;
}

export interface PredictResponse {
  generated_at: string;
  model_version: string;
  source: "ml_model" | "rules_fallback";
  recommended_category: string;
  recommended_category_label: string;
  confidence: number | null;
  alternatives: CategoryScore[];
  bmi: BmiInfo;
  explanation: string;
  safety_notice: string;
}

export interface ExercisePlanItem {
  name: string;
  equipment: string;
  target_muscle: string;
  sets: number;
  reps: string;
  rest_seconds: number;
  dataset_mean_rating: number;
  instructions: string;
}

export interface PlanDay {
  day: string;
  focus: string;
  duration_min: number;
  exercises: ExercisePlanItem[];
  notes?: string | null;
}

export interface PlanSummary {
  days_per_week: number;
  session_duration_min: number;
  estimated_weekly_minutes: number;
}

export interface PlanResponse {
  generated_at: string;
  model_version: string;
  source: "ml_model" | "rules_fallback";
  recommended_category: string;
  recommended_category_label: string;
  confidence: number | null;
  bmi: BmiInfo;
  weekly_plan: PlanDay[];
  summary: PlanSummary;
  explanation: string;
  safety_notice: string;
  planning_disclaimer: string;
}

export interface RecommendationRecord {
  id: string;
  user_id: string;
  category: string;
  category_label: string;
  source: string;
  confidence: number | null;
  profile: RecommenderInput;
  created_at: string;
}

export interface WorkoutSession {
  id: string;
  user_id: string;
  recommendation_id: string | null;
  category: string;
  title: string;
  duration_min: number;
  intensity: "low" | "moderate" | "high";
  calories_burned: number | null;
  calories_estimated: boolean;
  notes: string | null;
  completed: boolean;
  performed_at: string;
  created_at: string;
}

export interface Paginated<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface AnalyticsSummary {
  total_sessions: number;
  total_minutes: number;
  average_session_minutes: number;
  current_streak_days: number;
  total_calories: number;
  calories_records: number;
  recommendations_count: number;
  weekly_frequency: { week_start: string; sessions: number; minutes: number }[];
  category_breakdown: { category: string; sessions: number; minutes: number }[];
  duration_trend: { date: string; minutes: number; sessions: number }[];
  has_data: boolean;
  note: string;
}

export interface ModelInfo {
  available: boolean;
  model_version: string | null;
  selected_model: string | null;
  target: string | null;
  positive_class_label: string | null;
  features: { numeric: string[]; categorical: string[] } | null;
  classes: number[] | null;
  trained_at: string | null;
  n_training_samples: number | null;
  positive_rate: number | null;
  metrics: {
    cross_validation: Record<
      string,
      { accuracy: number; precision_macro: number; recall_macro: number; f1_macro: number }
    >;
    holdout: {
      accuracy: number;
      precision_macro: number;
      recall_macro: number;
      f1_macro: number;
      confusion_matrix: number[][];
    };
  } | null;
  feature_importance: { feature: string; importance: number }[] | null;
  category_stats: Record<string, { mean_rating: number; n_interactions: number; n_exercises: number }> | null;
  categories: string[];
  catalog_size: number;
  load_error: string | null;
  disclaimer: string | null;
}
