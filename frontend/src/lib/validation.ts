import { z } from "zod";

const goalValues = [
  "endurance",
  "fat_loss",
  "general_fitness",
  "mobility",
  "muscle_gain",
] as const;
const experienceValues = ["beginner", "intermediate", "advanced"] as const;
const injuryValues = ["none", "knee_pain", "back_pain", "shoulder_injury"] as const;
const activityValues = [
  "sedentary",
  "light",
  "moderate",
  "active",
  "very_active",
] as const;
const genderValues = ["male", "female", "other", "prefer_not_to_say"] as const;

export const registerSchema = z.object({
  full_name: z.string().min(1, "Name is required").max(120),
  email: z.string().email("Enter a valid email address"),
  password: z
    .string()
    .min(8, "Password must be at least 8 characters")
    .max(128, "Password is too long"),
});
export type RegisterForm = z.infer<typeof registerSchema>;

export const loginSchema = z.object({
  email: z.string().email("Enter a valid email address"),
  password: z.string().min(1, "Password is required"),
});
export type LoginForm = z.infer<typeof loginSchema>;

const numberFromInput = (min: number, max: number, label: string) =>
  z.coerce
    .number({ invalid_type_error: `${label} must be a number` })
    .min(min, `${label} must be at least ${min}`)
    .max(max, `${label} must be at most ${max}`);

export const profileSchema = z.object({
  age: numberFromInput(13, 100, "Age"),
  gender: z.enum(genderValues),
  height_cm: numberFromInput(100, 250, "Height"),
  weight_kg: numberFromInput(30, 300, "Weight"),
  fitness_goal: z.enum(goalValues),
  experience_level: z.enum(experienceValues),
  activity_level: z.enum(activityValues),
  injury_constraint: z.enum(injuryValues),
  workout_duration_min: numberFromInput(10, 180, "Session duration"),
  workout_frequency_per_week: numberFromInput(1, 7, "Weekly frequency"),
  medical_condition: z.string().max(300).optional().or(z.literal("")),
});
export type ProfileForm = z.infer<typeof profileSchema>;

export const recommenderSchema = z.object({
  age: numberFromInput(13, 100, "Age"),
  fitness_goal: z.enum(goalValues),
  experience_level: z.enum(experienceValues),
  injury_constraint: z.enum(injuryValues),
  height_cm: numberFromInput(100, 250, "Height").optional(),
  weight_kg: numberFromInput(30, 300, "Weight").optional(),
  workout_duration_min: numberFromInput(10, 180, "Session duration"),
  workout_frequency_per_week: numberFromInput(1, 7, "Weekly frequency"),
});
export type RecommenderForm = z.infer<typeof recommenderSchema>;

export const sessionSchema = z.object({
  category: z.string().min(1, "Category is required"),
  title: z.string().min(1, "Title is required").max(120),
  duration_min: numberFromInput(1, 600, "Duration"),
  intensity: z.enum(["low", "moderate", "high"]),
  calories_burned: z
    .union([z.coerce.number().min(0).max(5000), z.literal("")])
    .optional(),
  calories_estimated: z.boolean(),
  notes: z.string().max(500).optional().or(z.literal("")),
});
export type SessionForm = z.infer<typeof sessionSchema>;
