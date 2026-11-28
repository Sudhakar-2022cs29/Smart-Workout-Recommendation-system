import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { CheckCircle2, Circle, PlayCircle } from "lucide-react";
import { Alert, Button, Card, EmptyState, SectionHeading, Spinner } from "../components/ui";
import { api } from "../lib/api";
import type { PlanResponse, ProfilePublic, RecommenderInput } from "../types";

const STORAGE_KEY = "smartfit.plan.completed";

function loadCompleted(): Record<string, boolean> {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY) ?? "{}");
  } catch {
    return {};
  }
}

export default function WorkoutPlan() {
  const [plan, setPlan] = useState<PlanResponse | null>(null);
  const [state, setState] = useState<"loading" | "ready" | "noprofile" | "error">("loading");
  const [error, setError] = useState<string | null>(null);
  const [completed, setCompleted] = useState<Record<string, boolean>>(loadCompleted);
  const [loggedDay, setLoggedDay] = useState<string | null>(null);

  useEffect(() => {
    (async () => {
      try {
        const profile: ProfilePublic = await api.getProfile();
        const input: RecommenderInput = {
          age: profile.age,
          fitness_goal: profile.fitness_goal,
          experience_level: profile.experience_level,
          injury_constraint: profile.injury_constraint,
          height_cm: profile.height_cm,
          weight_kg: profile.weight_kg,
          workout_duration_min: profile.workout_duration_min,
          workout_frequency_per_week: profile.workout_frequency_per_week,
        };
        setPlan(await api.plan(input));
        setState("ready");
      } catch (err) {
        const message = err instanceof Error ? err.message : "Unable to build plan";
        if (message.toLowerCase().includes("profile")) setState("noprofile");
        else {
          setError(message);
          setState("error");
        }
      }
    })();
  }, []);

  const toggle = (key: string) => {
    setCompleted((prev) => {
      const next = { ...prev, [key]: !prev[key] };
      localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
      return next;
    });
  };

  const progress = useMemo(() => {
    if (!plan) return 0;
    const keys = plan.weekly_plan.flatMap((d) => d.exercises.map((e) => `${d.day}:${e.name}`));
    if (keys.length === 0) return 0;
    const done = keys.filter((k) => completed[k]).length;
    return Math.round((done / keys.length) * 100);
  }, [plan, completed]);

  const logSession = async (day: string, focus: string, duration: number) => {
    try {
      await api.logSession({
        category: plan?.recommended_category ?? "general",
        title: `${focus} session`,
        duration_min: duration,
        intensity: "moderate",
        notes: `From weekly plan (${day})`,
      });
      setLoggedDay(day);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to log session");
    }
  };

  if (state === "loading") return <Spinner label="Building your plan" />;
  if (state === "noprofile")
    return (
      <EmptyState
        title="Set up your profile first"
        message="We need a fitness profile to build a weekly plan."
        action={
          <Link to="/app/onboarding" className="btn-primary">
            Complete onboarding
          </Link>
        }
      />
    );
  if (state === "error") return <Alert tone="error">{error}</Alert>;
  if (!plan) return null;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Weekly workout plan</h1>
          <p className="muted mt-1 text-sm">
            {plan.summary.days_per_week} days · {plan.summary.session_duration_min} min per session ·
            focus: {plan.recommended_category_label}
          </p>
        </div>
        <div className="rounded-xl border border-slate-200 px-4 py-2 text-sm dark:border-white/10">
          <span className="muted">Completion </span>
          <span className="font-bold text-brand-600 dark:text-brand-300">{progress}%</span>
        </div>
      </div>

      {error && <Alert tone="error">{error}</Alert>}
      {loggedDay && (
        <Alert tone="success">Session for {loggedDay} logged. See it in your history.</Alert>
      )}

      <div className="grid gap-4 lg:grid-cols-2">
        {plan.weekly_plan.map((day) => (
          <Card key={day.day} className="card-pad">
            <SectionHeading
              title={`${day.day} · ${day.focus}`}
              subtitle={`${day.duration_min} minutes`}
              action={
                <Button variant="ghost" onClick={() => logSession(day.day, day.focus, day.duration_min)}>
                  <PlayCircle className="h-4 w-4" /> Log
                </Button>
              }
            />
            {day.notes && <p className="muted mb-3 text-xs">{day.notes}</p>}
            <ul className="space-y-2">
              {day.exercises.map((ex) => {
                const key = `${day.day}:${ex.name}`;
                const done = !!completed[key];
                return (
                  <li
                    key={key}
                    className="flex items-start gap-3 rounded-xl border border-slate-200 p-3 dark:border-white/10"
                  >
                    <button
                      aria-label={done ? "Mark incomplete" : "Mark complete"}
                      onClick={() => toggle(key)}
                      className="mt-0.5 text-brand-500"
                    >
                      {done ? <CheckCircle2 className="h-5 w-5" /> : <Circle className="h-5 w-5" />}
                    </button>
                    <div className="flex-1">
                      <p
                        className={`text-sm font-medium capitalize ${
                          done ? "text-slate-400 line-through" : "text-slate-900 dark:text-white"
                        }`}
                      >
                        {ex.name}
                      </p>
                      <p className="muted text-xs">
                        {ex.sets} × {ex.reps} · rest {ex.rest_seconds}s · {ex.target_muscle}
                      </p>
                    </div>
                  </li>
                );
              })}
            </ul>
          </Card>
        ))}
      </div>

      <Alert tone="warning" title="Before you train">
        {plan.safety_notice}
      </Alert>
    </div>
  );
}
