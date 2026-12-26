import { initials } from "@/lib/utils";

export default function CompanyAvatar({ name, logo, size = "h-10 w-10" }: { name?: string; logo?: string | null; size?: string }) {
  if (logo) {
    return <img src={logo} alt={name || "Company logo"} className={`${size} shrink-0 rounded-xl bg-white object-contain p-0.5`} />;
  }
  return (
    <div
      className={`${size} flex shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 to-teal-500 text-sm font-bold text-white`}
    >
      {initials(name)}
    </div>
  );
}
