import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { Dumbbell } from "lucide-react";
import { Alert, Button, Field, Input } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { loginSchema } from "../lib/validation";
import type { LoginForm } from "../lib/validation";

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation() as { state?: { from?: string } };
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginForm>({ resolver: zodResolver(loginSchema) });

  const onSubmit = async (values: LoginForm) => {
    setServerError(null);
    try {
      await login(values.email, values.password);
      navigate(location.state?.from ?? "/app", { replace: true });
    } catch (err) {
      setServerError(err instanceof Error ? err.message : "Unable to log in");
    }
  };

  return (
    <AuthShell title="Welcome back" subtitle="Log in to your SmartFit AI account">
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
        {serverError && <Alert tone="error">{serverError}</Alert>}
        <Field label="Email" htmlFor="email" error={errors.email?.message}>
          <Input id="email" type="email" autoComplete="email" placeholder="you@example.com" {...register("email")} />
        </Field>
        <Field label="Password" htmlFor="password" error={errors.password?.message}>
          <Input id="password" type="password" autoComplete="current-password" placeholder="••••••••" {...register("password")} />
        </Field>
        <Button type="submit" loading={isSubmitting} className="w-full">
          Log in
        </Button>
      </form>
      <p className="mt-6 text-center text-sm muted">
        No account?{" "}
        <Link to="/register" className="link">
          Create one
        </Link>
      </p>
    </AuthShell>
  );
}

export function AuthShell({
  title,
  subtitle,
  children,
}: {
  title: string;
  subtitle: string;
  children: React.ReactNode;
}) {
  return (
    <div className="grid min-h-screen place-items-center bg-slate-50 px-4 py-10 dark:bg-surface">
      <div className="w-full max-w-md">
        <Link to="/" className="mb-6 flex items-center justify-center gap-2">
          <span className="grid h-10 w-10 place-items-center rounded-xl bg-brand-500 text-slate-950">
            <Dumbbell className="h-5 w-5" />
          </span>
          <span className="text-lg font-bold text-slate-900 dark:text-white">SmartFit AI</span>
        </Link>
        <div className="card card-pad">
          <h1 className="text-xl font-bold text-slate-900 dark:text-white">{title}</h1>
          <p className="muted mt-1 text-sm">{subtitle}</p>
          <div className="mt-6">{children}</div>
        </div>
        <p className="mt-6 text-center text-xs muted">
          General fitness information only - not medical advice.
        </p>
      </div>
    </div>
  );
}
