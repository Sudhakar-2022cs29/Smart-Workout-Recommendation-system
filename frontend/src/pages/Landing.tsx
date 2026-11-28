import { Link } from "react-router-dom";
import {
  ArrowRight,
  BarChart3,
  BrainCircuit,
  CalendarDays,
  Dumbbell,
  HeartPulse,
  LineChart,
  ShieldCheck,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

const FEATURES = [
  {
    icon: BrainCircuit,
    title: "Machine-learned recommendations",
    body: "A Random Forest model trained on 11k+ real exercise ratings predicts the workout category you're most likely to rate highly.",
  },
  {
    icon: ShieldCheck,
    title: "Injury-aware & safe",
    body: "Stated limitations (knee, back, shoulder) are filtered by a transparent safety layer on top of the model.",
  },
  {
    icon: CalendarDays,
    title: "Structured weekly plans",
    body: "Get a day-by-day schedule built from real exercise names, with sets, reps and rest guidance.",
  },
  {
    icon: LineChart,
    title: "Real progress analytics",
    body: "Track sessions, minutes, streaks and frequency. Charts are built only from records you log.",
  },
  {
    icon: HeartPulse,
    title: "BMI, used responsibly",
    body: "BMI is calculated from your height and weight and presented as one rough indicator, not a diagnosis.",
  },
  {
    icon: BarChart3,
    title: "Explainable output",
    body: "Every recommendation states whether it came from the model or the rules fallback, with a confidence value.",
  },
];

const STEPS = [
  { n: "1", title: "Create your profile", body: "Tell us your age, goal, experience and any limitations." },
  { n: "2", title: "Get a prediction", body: "The model scores real exercises and recommends a category." },
  { n: "3", title: "Follow your plan", body: "Work through a weekly schedule with estimated duration." },
  { n: "4", title: "Track progress", body: "Log sessions to unlock personalised analytics." },
];

export default function Landing() {
  const { isAuthenticated } = useAuth();

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-surface">
      <header className="mx-auto flex max-w-6xl items-center justify-between px-4 py-5 sm:px-6">
        <div className="flex items-center gap-2">
          <span className="grid h-9 w-9 place-items-center rounded-xl bg-brand-500 text-slate-950">
            <Dumbbell className="h-5 w-5" />
          </span>
          <span className="text-lg font-bold text-slate-900 dark:text-white">SmartFit AI</span>
        </div>
        <div className="flex items-center gap-2">
          {isAuthenticated ? (
            <Link to="/app" className="btn-primary">
              Go to dashboard <ArrowRight className="h-4 w-4" />
            </Link>
          ) : (
            <>
              <Link to="/login" className="btn-ghost">
                Log in
              </Link>
              <Link to="/register" className="btn-primary">
                Get started
              </Link>
            </>
          )}
        </div>
      </header>

      <section className="mx-auto grid max-w-6xl items-center gap-10 px-4 py-12 sm:px-6 lg:grid-cols-2 lg:py-20">
        <div>
          <span className="badge bg-brand-500/15 text-brand-700 dark:text-brand-300">
            <BrainCircuit className="h-3.5 w-3.5" /> AI-powered fitness
          </span>
          <h1 className="mt-5 text-4xl font-black leading-tight tracking-tight text-slate-900 sm:text-5xl dark:text-white">
            Train smarter with recommendations backed by real data
          </h1>
          <p className="mt-5 max-w-xl text-lg muted">
            SmartFit AI turns your fitness profile into a data-driven workout category, a
            structured weekly plan and honest progress analytics - all in one clean dashboard.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link to={isAuthenticated ? "/app/recommender" : "/register"} className="btn-primary px-6 py-3">
              {isAuthenticated ? "Get a recommendation" : "Start free"}
              <ArrowRight className="h-4 w-4" />
            </Link>
            <a href="#how" className="btn-ghost px-6 py-3">
              How it works
            </a>
          </div>
          <p className="mt-4 max-w-md text-xs muted">
            General fitness information only - not medical advice. Consult a healthcare
            professional before starting a new program.
          </p>
        </div>

        <div className="card card-pad">
          <div className="flex items-center justify-between">
            <p className="text-sm font-semibold text-slate-900 dark:text-white">
              Model at a glance
            </p>
            <span className="badge bg-brand-500/15 text-brand-700 dark:text-brand-300">
              Random Forest
            </span>
          </div>
          <div className="mt-4 grid grid-cols-2 gap-3">
            {[
              { k: "11,165", v: "dataset rows" },
              { k: "1,327", v: "unique exercises" },
              { k: "0.75", v: "macro F1 (grouped CV)" },
              { k: "0.78", v: "holdout accuracy" },
            ].map((s) => (
              <div key={s.v} className="rounded-xl border border-slate-200 p-4 dark:border-white/10">
                <p className="text-2xl font-bold text-slate-900 dark:text-white">{s.k}</p>
                <p className="muted text-xs">{s.v}</p>
              </div>
            ))}
          </div>
          <p className="mt-4 text-xs muted">
            Metrics are measured on held-out users (GroupKFold by user) and reported honestly,
            including the model's limitations.
          </p>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-4 py-14 sm:px-6">
        <h2 className="text-center text-2xl font-bold text-slate-900 dark:text-white">
          Everything you need to train with confidence
        </h2>
        <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map(({ icon: Icon, title, body }) => (
            <div key={title} className="card card-pad">
              <span className="grid h-10 w-10 place-items-center rounded-xl bg-brand-500/15 text-brand-600 dark:text-brand-300">
                <Icon className="h-5 w-5" />
              </span>
              <h3 className="mt-4 font-semibold text-slate-900 dark:text-white">{title}</h3>
              <p className="muted mt-1.5 text-sm">{body}</p>
            </div>
          ))}
        </div>
      </section>

      <section id="how" className="mx-auto max-w-6xl px-4 py-14 sm:px-6">
        <h2 className="text-center text-2xl font-bold text-slate-900 dark:text-white">
          How it works
        </h2>
        <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {STEPS.map((s) => (
            <div key={s.n} className="card card-pad">
              <span className="grid h-9 w-9 place-items-center rounded-full bg-brand-500 text-sm font-bold text-slate-950">
                {s.n}
              </span>
              <h3 className="mt-4 font-semibold text-slate-900 dark:text-white">{s.title}</h3>
              <p className="muted mt-1 text-sm">{s.body}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-4 pb-20 sm:px-6">
        <div className="card flex flex-col items-center gap-5 bg-gradient-to-br from-brand-500/10 to-transparent px-6 py-12 text-center">
          <h2 className="max-w-2xl text-2xl font-bold text-slate-900 dark:text-white">
            Ready to get a personalised recommendation?
          </h2>
          <Link to={isAuthenticated ? "/app/recommender" : "/register"} className="btn-primary px-6 py-3">
            {isAuthenticated ? "Open the recommender" : "Create your free account"}
            <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </section>

      <footer className="border-t border-slate-200 py-8 text-center text-xs muted dark:border-white/5">
        SmartFit AI - general fitness information only, not a medical device or diagnosis.
      </footer>
    </div>
  );
}
