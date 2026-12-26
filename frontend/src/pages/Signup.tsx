import { Link } from "react-router";
import { MdLockOutline } from "react-icons/md";

// Self-service signup is disabled (as in the original app); accounts are
// created by the administrator with app/seed/create_company.py.
export default function SignupPage() {
  return (
    <div className="card card-body w-full max-w-sm text-center">
      <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-raised text-2xl text-ink-muted">
        <MdLockOutline />
      </div>
      <h1 className="mt-4 text-xl font-bold text-ink">Sign up is closed</h1>
      <p className="mt-2 text-sm text-ink-muted">Accounts are created by the administrator. Contact them to get access.</p>
      <Link to="/auth/login" className="btn-primary mt-6 w-full">
        Back to log in
      </Link>
    </div>
  );
}
