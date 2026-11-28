import type {
  ActivityLevel,
  ExperienceLevel,
  FitnessGoal,
  Gender,
  InjuryConstraint,
} from "../types";

export const GOALS: { value: FitnessGoal; label: string; hint: string }[] = [
  { value: "muscle_gain", label: "Muscle Gain", hint: "Build strength and size" },
  { value: "fat_loss", label: "Fat Loss", hint: "Reduce body fat" },
  { value: "endurance", label: "Endurance", hint: "Improve stamina" },
  { value: "mobility", label: "Mobility", hint: "Flexibility and joint health" },
  { value: "general_fitness", label: "General Fitness", hint: "Overall wellbeing" },
];

export const EXPERIENCE: { value: ExperienceLevel; label: string }[] = [
  { value: "beginner", label: "Beginner - new or returning" },
  { value: "intermediate", label: "Intermediate - training regularly" },
  { value: "advanced", label: "Advanced - consistent for years" },
];

export const INJURIES: { value: InjuryConstraint; label: string }[] = [
  { value: "none", label: "None" },
  { value: "knee_pain", label: "Knee pain" },
  { value: "back_pain", label: "Back pain" },
  { value: "shoulder_injury", label: "Shoulder injury" },
];

export const ACTIVITY: { value: ActivityLevel; label: string }[] = [
  { value: "sedentary", label: "Sedentary - little activity" },
  { value: "light", label: "Light - occasional activity" },
  { value: "moderate", label: "Moderate - active a few days a week" },
  { value: "active", label: "Active - most days" },
  { value: "very_active", label: "Very active - daily" },
];

export const GENDERS: { value: Gender; label: string }[] = [
  { value: "prefer_not_to_say", label: "Prefer not to say" },
  { value: "male", label: "Male" },
  { value: "female", label: "Female" },
  { value: "other", label: "Other" },
];

export const CATEGORY_LABELS: Record<string, string> = {
  "upper arms": "Upper Arms",
  "upper legs": "Upper Legs",
  "lower arms": "Lower Arms",
  "lower legs": "Lower Legs",
  back: "Back",
  chest: "Chest",
  waist: "Core / Waist",
  shoulders: "Shoulders",
  neck: "Neck",
  cardio: "Cardio",
};

export function categoryLabel(category: string): string {
  return CATEGORY_LABELS[category] ?? category;
}
