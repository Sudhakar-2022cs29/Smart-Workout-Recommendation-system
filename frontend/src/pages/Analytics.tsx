import { useEffect, useState } from "react";
import { Activity, CalendarCheck, Flame, Dumbbell } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Alert, Card, EmptyState, SectionHeading, Spinner, StatCard } from "../components/ui";
import { api } from "../lib/api";
import { categoryLabel } from "../lib/options";
import type { AnalyticsSummary } from "../types";

const COLORS = ["#7ac026", "#93d641", "#5e991b", "#ade46c", "#487519", "#cdf0a1"];

export default function Analytics() {
  const [data, setData] = useState<AnalyticsSummary | null>(null);
  const [state, setState] = useState<"loading" | "ready" | "error">("loading");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    (async () => {
      try {
        setData(await api.analytics(8, 30));
        setState("ready");
      } catch (err) {
        setError(err instanceof Error ? err.message : "Unable to load analytics");
        setState("error");
      }
    })();
  }, []);

  if (state === "loading") return <Spinner label="Crunching your numbers" />;
  if (state === "error") return <Alert tone="error">{error}</Alert>;
  if (!data) return null;

  if (!data.has_data) {
    return (
      <div className="space-y-6">
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Analytics</h1>
        <EmptyState
          title="No data to analyse yet"
          message={data.note}
        />
      </div>
    );
  }

  const trend = data.duration_trend.map((t) => ({ date: t.date.slice(5), minutes: t.minutes }));
  const pie = data.category_breakdown.map((c) => ({
    name: categoryLabel(c.category),
    value: c.minutes,
  }));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Analytics</h1>
        <p className="muted mt-1 text-sm">Everything here is calculated from your logged records.</p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard label="Sessions" value={data.total_sessions} icon={<CalendarCheck className="h-5 w-5" />} />
        <StatCard label="Total minutes" value={data.total_minutes} icon={<Activity className="h-5 w-5" />} />
        <StatCard label="Avg session" value={`${data.average_session_minutes} min`} icon={<Dumbbell className="h-5 w-5" />} />
        <StatCard label="Streak" value={`${data.current_streak_days} d`} icon={<Flame className="h-5 w-5" />} />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="card-pad">
          <SectionHeading title="Session duration trend" subtitle="Minutes per day (last 30 days)" />
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={trend}>
                <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.15} vertical={false} />
                <XAxis dataKey="date" fontSize={11} stroke="currentColor" tickLine={false} axisLine={false} />
                <YAxis fontSize={11} stroke="currentColor" tickLine={false} axisLine={false} width={28} />
                <Tooltip
                  contentStyle={{ borderRadius: 12, background: "rgba(15,23,42,0.95)", color: "#fff" }}
                />
                <Line type="monotone" dataKey="minutes" stroke="#7ac026" strokeWidth={2.5} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="card-pad">
          <SectionHeading title="Weekly frequency" subtitle="Sessions per week (last 8 weeks)" />
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.weekly_frequency.map((w) => ({ week: w.week_start.slice(5), sessions: w.sessions }))}>
                <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.15} vertical={false} />
                <XAxis dataKey="week" fontSize={11} stroke="currentColor" tickLine={false} axisLine={false} />
                <YAxis fontSize={11} stroke="currentColor" tickLine={false} axisLine={false} width={28} allowDecimals={false} />
                <Tooltip contentStyle={{ borderRadius: 12, background: "rgba(15,23,42,0.95)", color: "#fff" }} />
                <Bar dataKey="sessions" fill="#93d641" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="card-pad lg:col-span-2">
          <SectionHeading title="Category breakdown" subtitle="Minutes by workout category" />
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={pie} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={90} label>
                  {pie.map((_, i) => (
                    <Cell key={i} fill={COLORS[i % COLORS.length]} />
                  ))}
                </Pie>
                <Legend />
                <Tooltip contentStyle={{ borderRadius: 12, background: "rgba(15,23,42,0.95)", color: "#fff" }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      <Alert tone="info" title="About these numbers">
        {data.note}
        {data.calories_records > 0
          ? ` You have provided calories for ${data.calories_records} session(s), totalling ${data.total_calories} kcal.`
          : " No calorie values have been provided."}
      </Alert>
    </div>
  );
}
