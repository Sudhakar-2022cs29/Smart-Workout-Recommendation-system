import { describe, expect, it } from "vitest";
import { loginSchema, profileSchema, recommenderSchema, sessionSchema } from "../lib/validation";

describe("validation schemas", () => {
  it("rejects an invalid email and short password", () => {
    const result = loginSchema.safeParse({ email: "not-an-email", password: "" });
    expect(result.success).toBe(false);
    if (!result.success) {
      const fields = result.error.issues.map((i) => i.path[0]);
      expect(fields).toContain("email");
      expect(fields).toContain("password");
    }
  });

  it("accepts a valid profile and coerces numeric strings", () => {
    const result = profileSchema.safeParse({
      age: "42",
      gender: "male",
      height_cm: "180",
      weight_kg: "80",
      fitness_goal: "muscle_gain",
      experience_level: "intermediate",
      activity_level: "moderate",
      injury_constraint: "none",
      workout_duration_min: "60",
      workout_frequency_per_week: "5",
    });
    expect(result.success).toBe(true);
    if (result.success) {
      expect(result.data.age).toBe(42);
      expect(result.data.height_cm).toBe(180);
    }
  });

  it("rejects out-of-range age", () => {
    const result = recommenderSchema.safeParse({
      age: 200,
      fitness_goal: "endurance",
      experience_level: "beginner",
      injury_constraint: "none",
      workout_duration_min: 30,
      workout_frequency_per_week: 3,
    });
    expect(result.success).toBe(false);
  });

  it("validates session intensity values", () => {
    const ok = sessionSchema.safeParse({
      category: "cardio",
      title: "Run",
      duration_min: 30,
      intensity: "high",
      calories_estimated: false,
    });
    expect(ok.success).toBe(true);
    const bad = sessionSchema.safeParse({
      category: "cardio",
      title: "Run",
      duration_min: 30,
      intensity: "extreme",
      calories_estimated: false,
    });
    expect(bad.success).toBe(false);
  });
});
