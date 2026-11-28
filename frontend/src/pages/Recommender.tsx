import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { Bookmark, CheckCircle2, Dumbbell, Info, ShieldCheck } from "lucide-react";
import { Alert, Button, Card, Field, Input, SectionHeading, Select } from "../components/ui";
import { api } from "../lib/api";
import { EXPERIENCE, GOALS, INJURIES } from "../lib/options";
import { recommenderSchema } from "../lib/validation";
import type { RecommenderForm } from "../lib/validation";
import type { PlanResponse, PredictResponse, ProfilePublic } from "../types";

function bmiFrom(height?: number, weight?: number): number | null {
  if (!height || !weight) return null;
  const m = height / 100;
  return Math.round((weight / (m * m)) * 10) / 10;
}

export default function Recommender() {
  const [predict, setPredict] = useState<PredictResponse | null>(null);
  const [plan, setPlan] = useState<PlanResponse | null>(null);
  const [serverError, setServerError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);

  const {
    register,
    handleSubmit,
    reset,
    watch,
    formState: { errors, isSubmitting },
  } = useForm<RecommenderForm>({
    resolver: zodResolver(recommenderSchema),
    defaultValues: {
      age: 30,
      fitness_goal: "general_fitness",
      experience_level: "beginner",
      injury_constraint: "none",
      height_cm: 175,
      weight_kg: 75,
      workout_duration_min: 45,
      workout_frequency_per_week: 4,
    },
  });

  useEffect(() => {
    (async () => {
      try {
        const p: ProfilePublic = await api.getProfile();
        reset({
          age: p.age,
          fitness_goal: p.fitness_goal,
          experience_level: p.experience_level,
          injury_constraint: p.injury_constraint,
          height_cm: p.height_cm ?? 175,
          weight_kg: p.weight_kg ?? 75,
          workout_duration_min: p.workout_duration_min,
          workout_frequency_per_week: p.workout_frequency_per_week,
        });
      } catch {
        // no stored profile; keep defaults
      }
    })();
  }, [reset]);

  const height = watch("height_cm");
  const weight = watch("weight_kg");
  const liveBmi = bmiFrom(Number(height), Number(weight));

  const onSubmit = async (values: RecommenderForm) => {
    setServerError(null);
    setSaved(false);
    try {
      const payload = {
        ...values,
        age: Number(values.age),
        height_cm: Number(values.height_cm),
        weight_kg: Number(values.weight_kg),
        workout_duration_min: Number(values.workout_duration_min),
        workout_frequency_per_week: Number(values.workout_frequency_per_week),
      };
      const [pred, pl] = await Promise.all([api.predict(payload), api.plan(payload)]);
      setPredict(pred);
      setPlan(pl);
    } catch (err) {
      setServerError(err instanceof Error ? err.message : "Prediction failed");
    }
  };

  const saveRecommendation = async () => {
    if (!predict) return;
    try {
      const values = watch();
      await api.saveRecommendation({
        category: predict.recommended_category,
        source: predict.source,
        confidence: predict.confidence,
        profile: {
          age: Number(values.age),
          fitness_goal: values.fitness_goal,
          experience_level: values.experience_level,
          injury_constraint: values.injury_constraint,
          height_cm: Number(values.height_cm),
          weight_kg: Number(values.weight_kg),
          workout_duration_min: Number(values.workout_duration_min),
          workout_frequency_per_week: Number(values.workout_frequency_per_week),
        },
      });
      setSaved(true);
    } catch (err) {
      setServerError(err instanceof Error ? err.message : "Unable to save recommendation");
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Workout recommender</h1>
        <p className="muted mt-1 text-sm">
          Answer the questionnaire and get a model-driven category, explanation and weekly plan.
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-[380px_1fr]">
        <Card className="card-pad">
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-5" noValidate>
            {serverError && <Alert tone="error">{serverError}</Alert>}

            <div>
              <h2 className="section-title">Profile</h2>
              <div className="mt-3 grid grid-cols-2 gap-3">
                <Field label="Age" htmlFor="age" error={errors.age?.message}>
                  <Input id="age" type="number" {...register("age")} />
                </Field>
                <Field label="Height (cm)" htmlFor="height_cm" error={errors.height_cm?.message}>
                  <Input id="height_cm" type="number" {...register("height_cm")} />
                </Field>
                <Field label="Weight (kg)" htmlFor="weight_kg" error={errors.weight_kg?.message}>
                  <Input id="weight_kg" type="number" {...register("weight_kg")} />
                </Field>
                <Field label="BMI" htmlFor="bmi">
                  <Input id="bmi" value={liveBmi ?? ""} readOnly aria-live="polite" />
                </Field>
              </div>
            </div>

            <div>
              <h2 className="section-title">Goal & experience</h2>
              <div className="mt-3 space-y-3">
                <Field label="Primary goal" htmlFor="fitness_goal" error={errors.fitness_goal?.message}>
                  <Select id="fitness_goal" {...register("fitness_goal")}>
                    {GOALS.map((g) => (
                      <option key={g.value} value={g.value}>
                        {g.label}
                      </option>
                    ))}
                  </Select>
                </Field>
                <Field label="Experience" htmlFor="experience_level" error={errors.experience_level?.message}>
                  <Select id="experience_level" {...register("experience_level")}>
                    {EXPERIENCE.map((e) => (
                      <option key={e.value} value={e.value}>
                        {e.label}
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
            </div>

            <div>
              <h2 className="section-title">Schedule</h2>
              <div className="mt-3 grid grid-cols-2 gap-3">
                <Field label="Duration (min)" htmlFor="workout_duration_min" error={errors.workout_duration_min?.message}>
                  <Input id="workout_duration_min" type="number" {...register("workout_duration_min")} />
                </Field>
                <Field label="Per week" htmlFor="workout_frequency_per_week" error={errors.workout_frequency_per_week?.message}>
                  <Input id="workout_frequency_per_week" type="number" {...register("workout_frequency_per_week")} />
                </Field>
              </div>
            </div>

            <Button type="submit" loading={isSubmitting} className="w-full">
              <Dumbbell className="h-4 w-4" /> Get recommendation
            </Button>
          </form>
        </Card>

        <div className="space-y-6">
          {!predict && !plan && (
            <Card className="card-pad">
              <div className="flex flex-col items-center justify-center py-12 text-center">
                <span className="grid h-12 w-12 place-items-center rounded-2xl bg-brand-500/15 text-brand-600 dark:text-brand-300">
                  <Info className="h-6 w-6" />
                </span>
                <h3 className="mt-4 font-semibold text-slate-900 dark:text-white">
                  Your recommendation will appear here
                </h3>
                <p className="muted mt-1 max-w-sm text-sm">
                  Fill in the questionnaire and submit. The model scores real exercises and returns
                  a category, confidence and a structured weekly plan.
                </p>
              </div>
            </Card>
          )}

          {predict && (
            <Card className="card-pad">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <p className="muted text-sm">Recommended workout category</p>
                  <h2 className="text-3xl font-black text-slate-900 dark:text-white">
                    {predict.recommended_category_label}
                  </h2>
                </div>
                <div className="flex flex-col items-end gap-2">
                  <span
                    className={`badge ${
                      predict.source === "ml_model"
                        ? "bg-brand-500/15 text-brand-700 dark:text-brand-300"
                        : "bg-amber-500/15 text-amber-700 dark:text-amber-300"
                    }`}
                  >
                    {predict.source === "ml_model" ? "ML model" : "Rules fallback"}
                  </span>
                  {predict.confidence != null && (
                    <span className="text-sm font-semibold text-slate-700 dark:text-slate-200">
                      {(predict.confidence * 100).toFixed(0)}% confidence
                    </span>
                  )}
                </div>
              </div>

              <p className="mt-4 text-sm text-slate-700 dark:text-slate-300">{predict.explanation}</p>

              {predict.bmi.value != null && (
                <p className="muted mt-3 text-sm">
                  BMI {predict.bmi.value} ({predict.bmi.category}) - one rough indicator, not a
                  complete measure of health.
                </p>
              )}

              {predict.alternatives.length > 1 && (
                <div className="mt-4">
                  <p className="muted mb-2 text-xs font-semibold uppercase tracking-wide">
                    Category scores
                  </p>
                  <div className="flex flex-wrap gap-2">
                    {predict.alternatives.slice(0, 6).map((a) => (
                      <span
                        key={a.category}
                        className="badge border border-slate-200 text-slate-600 dark:border-white/10 dark:text-slate-300"
                      >
                        {a.label} · {(a.score * 100).toFixed(0)}%
                      </span>
                    ))}
                  </div>
                </div>
              )}

              <div className="mt-5 flex flex-wrap gap-3">
                <Button onClick={saveRecommendation} disabled={saved}>
                  {saved ? (
                    <>
                      <CheckCircle2 className="h-4 w-4" /> Saved
                    </>
                  ) : (
                    <>
                      <Bookmark className="h-4 w-4" /> Save recommendation
                    </>
                  )}
                </Button>
              </div>
            </Card>
          )}

          {plan && (
            <Card className="card-pad">
              <SectionHeading
                title="Your weekly plan"
                subtitle={`${plan.summary.days_per_week} days · ${plan.summary.session_duration_min} min per session · ~${plan.summary.estimated_weekly_minutes} min total`}
              />
              <div className="space-y-4">
                {plan.weekly_plan.map((day) => (
                  <div key={day.day} className="rounded-2xl border border-slate-200 dark:border-white/10">
                    <div className="flex items-center justify-between border-b border-slate-200 px-4 py-3 dark:border-white/10">
                      <p className="font-semibold text-slate-900 dark:text-white">
                        {day.day} · {day.focus}
                      </p>
                      <span className="muted text-xs">{day.duration_min} min</span>
                    </div>
                    <ul className="divide-y divide-slate-100 dark:divide-white/5">
                      {day.exercises.map((ex) => (
                        <li key={`${day.day}-${ex.name}`} className="px-4 py-3">
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <p className="text-sm font-medium capitalize text-slate-900 dark:text-white">
                              {ex.name}
                            </p>
                            <span className="badge bg-slate-100 text-slate-600 dark:bg-white/5 dark:text-slate-300">
                              {ex.sets} × {ex.reps} · rest {ex.rest_seconds}s
                            </span>
                          </div>
                          <p className="muted mt-1 text-xs">
                            {ex.target_muscle} · {ex.equipment} · dataset rating {ex.dataset_mean_rating}
                          </p>
                          <p className="mt-1 text-xs text-slate-600 dark:text-slate-400">{ex.instructions}</p>
                        </li>
                      ))}
                    </ul>
                  </div>
                ))}
              </div>
              <p className="muted mt-4 text-xs">{plan.planning_disclaimer}</p>
            </Card>
          )}

          {predict && (
            <Alert tone="warning" title="Safety first">
              <span className="flex items-start gap-2">
                <ShieldCheck className="mt-0.5 h-4 w-4 flex-shrink-0" />
                {predict.safety_notice}
              </span>
            </Alert>
          )}
        </div>
      </div>
    </div>
  );
}
