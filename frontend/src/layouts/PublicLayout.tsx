import { Outlet } from "react-router";
import ThemeToggle from "@/components/ThemeToggle";
import { FaFacebookF, FaInstagram, FaLinkedin } from "react-icons/fa";

const SOCIAL = [
  { href: "https://www.facebook.com/profile.php?id=100004197647427", icon: FaFacebookF, label: "Facebook" },
  { href: "https://www.instagram.com/muhammad_____nadeem?igsh=NGppdWt3NmJiYmRw", icon: FaInstagram, label: "Instagram" },
  { href: "https://www.linkedin.com/in/muhammadnadeem10", icon: FaLinkedin, label: "LinkedIn" },
];

// Layout for the login and signup pages.
export default function PublicLayout() {
  return (
    <div className="flex min-h-screen flex-col bg-[radial-gradient(ellipse_at_top,_rgb(var(--c-brand)/0.12),_transparent_60%)]">
      <main className="flex flex-1 items-center justify-center px-6 py-12">
        <Outlet />
      </main>

      <footer className="border-t border-line py-6">
        <div className="mx-auto flex max-w-6xl flex-col items-center justify-between gap-3 px-6 sm:flex-row">
          <p className="text-xs text-ink-subtle">© {new Date().getFullYear()} Nadeem. All rights reserved.</p>
          <div className="flex items-center gap-1">
            <ThemeToggle className="mr-2" />
            {SOCIAL.map(({ href, icon: Icon, label }) => (
              <a key={href} href={href} target="_blank" rel="noreferrer" aria-label={label} className="icon-btn text-base">
                <Icon />
              </a>
            ))}
          </div>
        </div>
      </footer>
    </div>
  );
}
