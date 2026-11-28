import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { Alert, Button, Field, Input, Select } from "../components/ui";
import { api } from "../lib/api";
import type { ProfilePublic } from "../types";
import { ACTIVITY, EXPERIENCE, GENDERS, GOALS, INJURIES } from "../lib/options";
import { profileSchema } from "../lib/validation";
import type { ProfileForm } from "../lib/validation";

export default function Onboarding() {
  const navigate = useNavigate();
  const [serverError, setServerError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<ProfileForm>({
    resolver: zodResolver(profileSchema),
    defaultValues: {
      age: 30,
      gender: "prefer_not_to_say",
      height_cm: 175,
      weight_kg: 75,
      fitness_goal: "general_fitness",
      experience_level: "beginner",
      activity_level: "moderate",
      injury_constraint: "none",
      workout_duration_min: 45,
      workout_frequency_per_week: 4,
      medical_condition: "",
    },
  });

  useEffect(() => {
    (async () => {
      try {
        const profile: ProfilePublic = await api.getProfile();
        reset({
          age: profile.age,
          gender: profile.gender ?? "prefer_not_to_say",
          height_cm: profile.height_cm ?? 175,
          weight_kg: profile.weight_kg ?? 75,
          fitness_goal: profile.fitness_goal,
          experience_level: profile.experience_level,
          activity_level: profile.activity_level,
          injury_constraint: profile.injury_constraint,
          workout_duration_min: profile.workout_duration_min,
          workout_frequency_per_week: profile.workout_frequency_per_week,
          medical_condition: profile.medical_condition ?? "",
        });
      } catch {
        // no profile yet - defaults are fine
      } finally {
        setLoading(false);
      }
    })();
  }, [reset]);

  const onSubmit = async (values: ProfileForm) => {
    setServerError(null);
    try {
      await api.saveProfile({
        ...values,
        height_cm: Number(values.height_cm),
        weight_kg: Number(values.weight_kg),
        age: Number(values.age),
        workout_duration_min: Number(values.workout_duration_min),
        workout_frequency_per_week: Number(values.workout_frequency_per_week),
        medical_condition: values.medical_condition || null,
      });
      navigate("/app/recommender");
    } catch (err) {
      setServerError(err instanceof Error ? err.message : "Unable to save your profile");
    }
  };

  return (
    <div className="mx-auto max-w-3xl">
      <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Your fitness profile</h1>
      <p className="muted mt-1 text-sm">
        This powers your recommendations. Only age, goal, experience and limitations are used
        by the model; the rest drives BMI and planning.
      </p>

      <form onSubmit={handleSubmit(onSubmit)} className="mt-6 space-y-6" noValidate>
        {serverError && <Alert tone="error">{serverError}</Alert>}

        <section className="card card-pad">
          <h2 className="section-title">About you</h2>
          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            <Field label="Age" htmlFor="age" error={errors.age?.message}>
              <Input id="age" type="number" disabled={loading} {...register("age")} />
            </Field>
            <Field label="Gender (optional, not used by the model)" htmlFor="gender">
              <Select id="gender" disabled={loading} {...register("gender")}>
                {GENDERS.map((g) => (
                  <option key={g.value} value={g.value}>
                    {g.label}
                  </option>
                ))}
              </Select>
            </Field>
            <Field label="Height (cm)" htmlFor="height_cm" error={errors.height_cm?.message}>
              <Input id="height_cm" type="number" disabled={loading} {...register("height_cm")} />
            </Field>
            <Field label="Weight (kg)" htmlFor="weight_kg" error={errors.weight_kg?.message}>
              <Input id="weight_kg" type="number" disabled={loading} {...register("weight_kg")} />
            </Field>
          </div>
        </section>

        <section className="card card-pad">
          <h2 className="section-title">Goal & experience</h2>
          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            <Field label="Primary goal" htmlFor="fitness_goal" error={errors.fitness_goal?.message}>
              <Select id="fitness_goal" {...register("fitness_goal")}>
                {GOALS.map((g) => (
                  <option key={g.value} value={g.value}>
                    {g.label}
                  </option>
                ))}
              </Select>
            </Field>
            <Field label="Experience level" htmlFor="experience_level" error={errors.experience_level?.message}>
              <Select id="experience_level" {...register("experience_level")}>
                {EXPERIENCE.map((e) => (
                  <option key={e.value} value={e.value}>
                    {e.label}
                  </option>
                ))}
              </Select>
            </Field>
            <Field label="Activity level" htmlFor="activity_level" error={errors.activity_level?.message}>
              <Select id="activity_level" {...register("activity_level")}>
                {ACTIVITY.map((a) => (
                  <option key={a.value} value={a.value}>
                    {a.label}
                  </option>
                ))}
              </Select>
            </Field>
            <Field label="Injury / limitation" htmlFor="injury_constraint" error={errors.injury_constraint?.message}>
              <Select id="injury_constraint" {...register("injury_constraint")}>
                {INJURIES.map((i) => (
                  <option key={i.value} value={i.value}>
                    {i.label}
                  </option>
                ))}
              </Select>
            </Field>
          </div>
          <div className="mt-4">
            <Field
              label="Other medical notes (optional)"
              htmlFor="medical_condition"
              hint="Stored privately and used only to remind you to consult a professional."
            >
              <Input id="medical_condition" disabled={loading} {...register("medical_condition")} />
            </Field>
          </div>
        </section>

        <section className="card card-pad">
          <h2 className="section-title">Schedule</h2>
          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            <Field label="Session duration (minutes)" htmlFor="workout_duration_min" error={errors.workout_duration_min?.message}>
              <Input id="workout_duration_min" type="number" {...register("workout_duration_min")} />
            </Field>
            <Field label="Sessions per week" htmlFor="workout_frequency_per_week" error={errors.workout_frequency_per_week?.message}>
              <Input id="workout_frequency_per_week" type="number" {...register("workout_frequency_per_week")} />
            </Field>
          </div>
        </section>

        <Alert tone="info">
          SmartFit AI provides general fitness information only. If you have a significant medical
          condition, consult a qualified healthcare professional before training.
        </Alert>

        <div className="flex justify-end gap-3">
          <Button type="button" variant="ghost" onClick={() => navigate("/app")}>
            Skip for now
          </Button>
          <Button type="submit" loading={isSubmitting}>
            Save profile
          </Button>
        </div>
      </form>
    </div>
  );
}
