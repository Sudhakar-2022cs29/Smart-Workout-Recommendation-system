import { useCallback, useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { CalendarPlus, Dumbbell } from "lucide-react";
import { Alert, Button, Card, EmptyState, Field, Input, SectionHeading, Select, Spinner } from "../components/ui";
import { api } from "../lib/api";
import { CATEGORY_LABELS } from "../lib/options";
import { sessionSchema } from "../lib/validation";
import type { SessionForm } from "../lib/validation";
import type { RecommendationRecord, WorkoutSession } from "../types";

const categories = Object.keys(CATEGORY_LABELS);

export default function History() {
  const [tab, setTab] = useState<"sessions" | "recommendations">("sessions");
  const [sessions, setSessions] = useState<WorkoutSession[]>([]);
  const [recs, setRecs] = useState<RecommendationRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [categoryFilter, setCategoryFilter] = useState("");
  const [sort, setSort] = useState("performed_at");
  const [showForm, setShowForm] = useState(false);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<SessionForm>({
    resolver: zodResolver(sessionSchema),
    defaultValues: { category: "cardio", title: "Workout session", duration_min: 45, intensity: "moderate", calories_estimated: false },
  });

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      if (tab === "sessions") {
        const res = await api.sessionHistory(1, 20, categoryFilter || undefined, sort, "desc");
        setSessions(res.items);
      } else {
        const res = await api.recommendationHistory(1, 20, categoryFilter || undefined);
        setRecs(res.items);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load history");
    } finally {
      setLoading(false);
    }
  }, [tab, categoryFilter, sort]);

  useEffect(() => {
    load();
  }, [load]);

  const onSubmit = async (values: SessionForm) => {
    try {
      await api.logSession({
        category: values.category,
        title: values.title,
        duration_min: Number(values.duration_min),
        intensity: values.intensity,
        calories_burned:
          values.calories_burned === "" || values.calories_burned == null
            ? null
            : Number(values.calories_burned),
        calories_estimated: values.calories_estimated,
        notes: values.notes || null,
      });
      reset({
        category: "cardio",
        title: "Workout session",
        duration_min: 45,
        intensity: "moderate",
        calories_estimated: false,
      });
      setShowForm(false);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to log session");
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Workout history</h1>
          <p className="muted mt-1 text-sm">Your saved recommendations and logged sessions.</p>
        </div>
        <Button onClick={() => setShowForm((s) => !s)}>
          <CalendarPlus className="h-4 w-4" /> Log session
        </Button>
      </div>

      {error && <Alert tone="error">{error}</Alert>}

      {showForm && (
        <Card className="card-pad">
          <SectionHeading title="Log a completed session" />
          <form onSubmit={handleSubmit(onSubmit)} className="grid gap-4 sm:grid-cols-2" noValidate>
            <Field label="Category" htmlFor="category" error={errors.category?.message}>
              <Select id="category" {...register("category")}>
                {categories.map((c) => (
                  <option key={c} value={c}>
                    {CATEGORY_LABELS[c]}
                  </option>
                ))}
              </Select>
            </Field>
            <Field label="Title" htmlFor="title" error={errors.title?.message}>
              <Input id="title" {...register("title")} />
            </Field>
            <Field label="Duration (min)" htmlFor="duration_min" error={errors.duration_min?.message}>
              <Input id="duration_min" type="number" {...register("duration_min")} />
            </Field>
            <Field label="Intensity" htmlFor="intensity" error={errors.intensity?.message}>
              <Select id="intensity" {...register("intensity")}>
                <option value="low">Low</option>
                <option value="moderate">Moderate</option>
                <option value="high">High</option>
              </Select>
            </Field>
            <Field
              label="Calories (optional)"
              htmlFor="calories_burned"
              hint="Only enter measured or clearly estimated values."
              error={errors.calories_burned?.message}
            >
              <Input id="calories_burned" type="number" placeholder="e.g. 320" {...register("calories_burned")} />
            </Field>
            <Field label="Notes" htmlFor="notes">
              <Input id="notes" {...register("notes")} />
            </Field>
            <label className="flex items-center gap-2 text-sm sm:col-span-2">
              <input type="checkbox" className="h-4 w-4 rounded" {...register("calories_estimated")} />
              I estimated these calories (not measured)
            </label>
            <div className="flex justify-end gap-3 sm:col-span-2">
              <Button type="button" variant="ghost" onClick={() => setShowForm(false)}>
                Cancel
              </Button>
              <Button type="submit" loading={isSubmitting}>
                Save session
              </Button>
            </div>
          </form>
        </Card>
      )}

      <div className="flex flex-wrap items-center gap-3">
        <div className="flex rounded-xl border border-slate-200 p-1 dark:border-white/10">
          {(["sessions", "recommendations"] as const).map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`rounded-lg px-4 py-1.5 text-sm font-medium capitalize transition ${
                tab === t
                  ? "bg-brand-500 text-slate-950"
                  : "text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-white/5"
              }`}
            >
              {t}
            </button>
          ))}
        </div>
        <Select value={categoryFilter} onChange={(e) => setCategoryFilter(e.target.value)} className="max-w-[180px]">
          <option value="">All categories</option>
          {categories.map((c) => (
            <option key={c} value={c}>
              {CATEGORY_LABELS[c]}
            </option>
          ))}
        </Select>
        {tab === "sessions" && (
          <Select value={sort} onChange={(e) => setSort(e.target.value)} className="max-w-[200px]">
            <option value="performed_at">Sort: Date</option>
            <option value="duration_min">Sort: Duration</option>
            <option value="created_at">Sort: Logged</option>
          </Select>
        )}
      </div>

      {loading ? (
        <Spinner label="Loading history" />
      ) : tab === "sessions" ? (
        sessions.length === 0 ? (
          <EmptyState
            title="No sessions yet"
            message="Log completed workouts to build your history and analytics."
            action={<Button onClick={() => setShowForm(true)}>Log your first session</Button>}
          />
        ) : (
          <Card className="divide-y divide-slate-100 dark:divide-white/5">
            {sessions.map((s) => (
              <div key={s.id} className="flex flex-wrap items-center justify-between gap-2 px-5 py-4">
                <div className="flex items-center gap-3">
                  <span className="grid h-9 w-9 place-items-center rounded-xl bg-brand-500/15 text-brand-600 dark:text-brand-300">
                    <Dumbbell className="h-4 w-4" />
                  </span>
                  <div>
                    <p className="text-sm font-medium text-slate-900 dark:text-white">{s.title}</p>
                    <p className="muted text-xs">
                      {CATEGORY_LABELS[s.category] ?? s.category} · {new Date(s.performed_at).toLocaleString()}
                      {s.calories_burned != null && (
                        <> · {s.calories_burned} kcal{s.calories_estimated ? " (est.)" : ""}</>
                      )}
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <span className="badge bg-slate-100 capitalize text-slate-600 dark:bg-white/5 dark:text-slate-300">
                    {s.intensity}
                  </span>
                  <span className="text-sm font-semibold text-slate-700 dark:text-slate-200">
                    {s.duration_min} min
                  </span>
                </div>
              </div>
            ))}
          </Card>
        )
      ) : recs.length === 0 ? (
        <EmptyState title="No saved recommendations" message="Save a recommendation from the recommender page." />
      ) : (
        <Card className="divide-y divide-slate-100 dark:divide-white/5">
          {recs.map((r) => (
            <div key={r.id} className="flex flex-wrap items-center justify-between gap-2 px-5 py-4">
              <div>
                <p className="text-sm font-semibold text-slate-900 dark:text-white">{r.category_label}</p>
                <p className="muted text-xs">
                  {new Date(r.created_at).toLocaleString()} · goal {r.profile.fitness_goal} ·{" "}
                  {r.profile.injury_constraint}
                </p>
              </div>
              <span className="badge bg-brand-500/15 text-brand-700 dark:text-brand-300">
                {r.source === "ml_model" ? "ML model" : "Rules"}
                {r.confidence != null ? ` · ${(r.confidence * 100).toFixed(0)}%` : ""}
              </span>
            </div>
          ))}
        </Card>
      )}
    </div>
  );
}
