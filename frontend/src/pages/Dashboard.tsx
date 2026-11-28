import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Activity, CalendarCheck, Dumbbell, Flame, TrendingUp } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Alert, Card, EmptyState, SectionHeading, Spinner, StatCard } from "../components/ui";
import { api } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { categoryLabel } from "../lib/options";
import type { AnalyticsSummary, RecommendationRecord, WorkoutSession } from "../types";

export default function Dashboard() {
  const { user } = useAuth();
  const [summary, setSummary] = useState<AnalyticsSummary | null>(null);
  const [sessions, setSessions] = useState<WorkoutSession[]>([]);
  const [recs, setRecs] = useState<RecommendationRecord[]>([]);
  const [state, setState] = useState<"loading" | "ready" | "error">("loading");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    (async () => {
      try {
        const [an, se, re] = await Promise.all([
          api.analytics(),
          api.sessionHistory(1, 5),
          api.recommendationHistory(1, 3),
        ]);
        setSummary(an);
        setSessions(se.items);
        setRecs(re.items);
        setState("ready");
      } catch (err) {
        setError(err instanceof Error ? err.message : "Unable to load dashboard");
        setState("error");
      }
    })();
  }, []);

  if (state === "loading") return <Spinner label="Loading your dashboard" />;
  if (state === "error") return <Alert tone="error">{error}</Alert>;

  const weekly = summary?.weekly_frequency.map((w) => ({
    week: w.week_start.slice(5),
    minutes: w.minutes,
    sessions: w.sessions,
  })) ?? [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
            Hi {user?.full_name?.split(" ")[0] ?? "there"} 👋
          </h1>
          <p className="muted mt-1 text-sm">Here's your training overview based on real records.</p>
        </div>
        <Link to="/app/recommender" className="btn-primary">
          <Dumbbell className="h-4 w-4" /> New recommendation
        </Link>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard label="Sessions logged" value={summary?.total_sessions ?? 0} icon={<CalendarCheck className="h-5 w-5" />} />
        <StatCard label="Total minutes" value={summary?.total_minutes ?? 0} icon={<Activity className="h-5 w-5" />} />
        <StatCard label="Current streak" value={`${summary?.current_streak_days ?? 0} d`} icon={<Flame className="h-5 w-5" />} />
        <StatCard label="Recommendations" value={summary?.recommendations_count ?? 0} icon={<TrendingUp className="h-5 w-5" />} />
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="card-pad lg:col-span-2">
          <SectionHeading title="Weekly activity" subtitle="Minutes trained per week (last 8 weeks)" />
          {weekly.some((w) => w.minutes > 0) ? (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={weekly}>
                  <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.15} vertical={false} />
                  <XAxis dataKey="week" fontSize={12} stroke="currentColor" tickLine={false} axisLine={false} />
                  <YAxis fontSize={12} stroke="currentColor" tickLine={false} axisLine={false} width={32} />
                  <Tooltip
                    contentStyle={{
                      borderRadius: 12,
                      border: "1px solid rgba(148,163,184,0.3)",
                      background: "rgba(15,23,42,0.95)",
                      color: "#fff",
                    }}
                  />
                  <Bar dataKey="minutes" fill="#7ac026" radius={[6, 6, 0, 0]} name="Minutes" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <EmptyState
              title="No activity yet"
              message="Log a completed session to see your weekly training volume."
              action={
                <Link to="/app/history" className="btn-primary">
                  Log a session
                </Link>
              }
            />
          )}
        </Card>

        <Card className="card-pad">
          <SectionHeading title="Latest recommendation" />
          {recs.length === 0 ? (
            <div className="text-sm muted">
              <p>No saved recommendations yet.</p>
              <Link to="/app/recommender" className="link mt-2 inline-block">
                Get your first recommendation
              </Link>
            </div>
          ) : (
            <div className="space-y-3">
              {recs.map((r) => (
                <div key={r.id} className="rounded-xl border border-slate-200 p-3 dark:border-white/10">
                  <div className="flex items-center justify-between">
                    <p className="font-semibold text-slate-900 dark:text-white">{r.category_label}</p>
                    <span className="badge bg-brand-500/15 text-brand-700 dark:text-brand-300">
                      {r.source === "ml_model" ? "ML model" : "Rules"}
                    </span>
                  </div>
                  <p className="muted mt-1 text-xs">
                    {r.confidence != null ? `${(r.confidence * 100).toFixed(0)}% confidence · ` : ""}
                    {new Date(r.created_at).toLocaleDateString()}
                  </p>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>

      <Card className="card-pad">
        <SectionHeading
          title="Recent activity"
          subtitle="Your last logged workouts"
          action={
            <Link to="/app/history" className="link text-sm">
              View all
            </Link>
          }
        />
        {sessions.length === 0 ? (
          <EmptyState title="Nothing logged yet" message="Completed workouts will appear here." />
        ) : (
          <ul className="divide-y divide-slate-100 dark:divide-white/5">
            {sessions.map((s) => (
              <li key={s.id} className="flex items-center justify-between py-3">
                <div className="flex items-center gap-3">
                  <span className="grid h-9 w-9 place-items-center rounded-xl bg-brand-500/15 text-brand-600 dark:text-brand-300">
                    <Dumbbell className="h-4 w-4" />
                  </span>
                  <div>
                    <p className="text-sm font-medium text-slate-900 dark:text-white">{s.title}</p>
                    <p className="muted text-xs">
                      {categoryLabel(s.category)} · {new Date(s.performed_at).toLocaleDateString()}
                    </p>
                  </div>
                </div>
                <span className="text-sm font-semibold text-slate-700 dark:text-slate-200">
                  {s.duration_min} min
                </span>
              </li>
            ))}
          </ul>
        )}
      </Card>

      {!summary?.has_data && (
        <Alert tone="info" title="Get started">
          Complete your profile and log your first session. Analytics only ever reflect data you
          record - SmartFit AI does not invent numbers.
        </Alert>
      )}
    </div>
  );
}
