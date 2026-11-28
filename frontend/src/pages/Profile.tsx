import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { LogOut, Moon, Sun } from "lucide-react";
import { Alert, Button, Card, Field, Input, SectionHeading, Select, Spinner } from "../components/ui";
import { api } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import { ACTIVITY, EXPERIENCE, GENDERS, GOALS, INJURIES } from "../lib/options";
import { profileSchema } from "../lib/validation";
import type { ProfileForm } from "../lib/validation";
import type { ModelInfo, ProfilePublic } from "../types";

export default function Profile() {
  const { user, logout } = useAuth();
  const { theme, setTheme } = useTheme();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [model, setModel] = useState<ModelInfo | null>(null);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<ProfileForm>({ resolver: zodResolver(profileSchema) });

  useEffect(() => {
    (async () => {
      try {
        const p: ProfilePublic = await api.getProfile();
        reset({
          age: p.age,
          gender: p.gender ?? "prefer_not_to_say",
          height_cm: p.height_cm ?? 175,
          weight_kg: p.weight_kg ?? 75,
          fitness_goal: p.fitness_goal,
          experience_level: p.experience_level,
          activity_level: p.activity_level,
          injury_constraint: p.injury_constraint,
          workout_duration_min: p.workout_duration_min,
          workout_frequency_per_week: p.workout_frequency_per_week,
          medical_condition: p.medical_condition ?? "",
        });
      } catch {
        // profile may not exist yet
      }
      try {
        setModel(await api.modelInfo());
      } catch {
        // model info optional
      }
      setLoading(false);
    })();
  }, [reset]);

  const onSubmit = async (values: ProfileForm) => {
    setError(null);
    setSaved(false);
    try {
      await api.saveProfile({
        ...values,
        age: Number(values.age),
        height_cm: Number(values.height_cm),
        weight_kg: Number(values.weight_kg),
        workout_duration_min: Number(values.workout_duration_min),
        workout_frequency_per_week: Number(values.workout_frequency_per_week),
        medical_condition: values.medical_condition || null,
      });
      setSaved(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to save profile");
    }
  };

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  if (loading) return <Spinner label="Loading settings" />;

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Profile & settings</h1>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="card-pad lg:col-span-2">
          <SectionHeading title="Fitness profile" subtitle="Update your details and schedule" />
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
            {error && <Alert tone="error">{error}</Alert>}
            {saved && <Alert tone="success">Profile updated.</Alert>}
            <div className="grid gap-4 sm:grid-cols-2">
              <Field label="Age" htmlFor="age" error={errors.age?.message}>
                <Input id="age" type="number" {...register("age")} />
              </Field>
              <Field label="Gender" htmlFor="gender">
                <Select id="gender" {...register("gender")}>
                  {GENDERS.map((g) => (
                    <option key={g.value} value={g.value}>
                      {g.label}
                    </option>
                  ))}
                </Select>
              </Field>
              <Field label="Height (cm)" htmlFor="height_cm" error={errors.height_cm?.message}>
                <Input id="height_cm" type="number" {...register("height_cm")} />
              </Field>
              <Field label="Weight (kg)" htmlFor="weight_kg" error={errors.weight_kg?.message}>
                <Input id="weight_kg" type="number" {...register("weight_kg")} />
              </Field>
              <Field label="Goal" htmlFor="fitness_goal">
                <Select id="fitness_goal" {...register("fitness_goal")}>
                  {GOALS.map((g) => (
                    <option key={g.value} value={g.value}>
                      {g.label}
                    </option>
                  ))}
                </Select>
              </Field>
              <Field label="Experience" htmlFor="experience_level">
                <Select id="experience_level" {...register("experience_level")}>
                  {EXPERIENCE.map((e) => (
                    <option key={e.value} value={e.value}>
                      {e.label}
                    </option>
                  ))}
                </Select>
              </Field>
              <Field label="Activity level" htmlFor="activity_level">
                <Select id="activity_level" {...register("activity_level")}>
                  {ACTIVITY.map((a) => (
                    <option key={a.value} value={a.value}>
                      {a.label}
                    </option>
                  ))}
                </Select>
              </Field>
              <Field label="Injury / limitation" htmlFor="injury_constraint">
                <Select id="injury_constraint" {...register("injury_constraint")}>
                  {INJURIES.map((i) => (
                    <option key={i.value} value={i.value}>
                      {i.label}
                    </option>
                  ))}
                </Select>
              </Field>
              <Field label="Session duration (min)" htmlFor="workout_duration_min">
                <Input id="workout_duration_min" type="number" {...register("workout_duration_min")} />
              </Field>
              <Field label="Sessions per week" htmlFor="workout_frequency_per_week">
                <Input id="workout_frequency_per_week" type="number" {...register("workout_frequency_per_week")} />
              </Field>
            </div>
            <Field label="Medical notes (optional)" htmlFor="medical_condition">
              <Input id="medical_condition" {...register("medical_condition")} />
            </Field>
            <div className="flex justify-end">
              <Button type="submit" loading={isSubmitting}>
                Save changes
              </Button>
            </div>
          </form>
        </Card>

        <div className="space-y-6">
          <Card className="card-pad">
            <SectionHeading title="Account" />
            <dl className="space-y-2 text-sm">
              <div className="flex justify-between">
                <dt className="muted">Name</dt>
                <dd className="font-medium text-slate-900 dark:text-white">{user?.full_name}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="muted">Email</dt>
                <dd className="max-w-[180px] truncate font-medium text-slate-900 dark:text-white">
                  {user?.email}
                </dd>
              </div>
            </dl>
            <Button variant="danger" className="mt-4 w-full" onClick={handleLogout}>
              <LogOut className="h-4 w-4" /> Log out
            </Button>
          </Card>

          <Card className="card-pad">
            <SectionHeading title="Appearance" />
            <div className="flex gap-2">
              <Button
                variant={theme === "light" ? "primary" : "ghost"}
                onClick={() => setTheme("light")}
                className="flex-1"
              >
                <Sun className="h-4 w-4" /> Light
              </Button>
              <Button
                variant={theme === "dark" ? "primary" : "ghost"}
                onClick={() => setTheme("dark")}
                className="flex-1"
              >
                <Moon className="h-4 w-4" /> Dark
              </Button>
            </div>
          </Card>

          {model && (
            <Card className="card-pad">
              <SectionHeading title="Model" />
              <dl className="space-y-2 text-sm">
                <div className="flex justify-between">
                  <dt className="muted">Algorithm</dt>
                  <dd className="font-medium">{model.selected_model ?? "-"}</dd>
                </div>
                <div className="flex justify-between">
                  <dt className="muted">Version</dt>
                  <dd className="font-medium">{model.model_version ?? "-"}</dd>
                </div>
                <div className="flex justify-between">
                  <dt className="muted">Categories</dt>
                  <dd className="font-medium">{model.categories.length}</dd>
                </div>
                <div className="flex justify-between">
                  <dt className="muted">Holdout accuracy</dt>
                  <dd className="font-medium">
                    {model.metrics ? model.metrics.holdout.accuracy.toFixed(3) : "-"}
                  </dd>
                </div>
              </dl>
              <p className="muted mt-3 text-xs">{model.disclaimer}</p>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
