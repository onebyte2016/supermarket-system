"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { logout } from "@/lib/api";

const NAV_ITEMS = [
  { href: "/dashboard", label: "Dashboard" },
  { href: "/pos", label: "Point of Sale" },
  { href: "/inventory", label: "Inventory" },
];

export default function AppShell({ children }: { children: React.ReactNode }) {
  const router = useRouter();

  function handleLogout() {
    logout();
    router.push("/login");
  }

  return (
    <div className="flex min-h-screen">
      <aside className="w-56 shrink-0 bg-navy text-white">
        <div className="px-5 py-6 text-lg font-semibold">Supermarket HQ</div>
        <nav className="flex flex-col gap-1 px-2">
          {NAV_ITEMS.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className="rounded px-3 py-2 text-sm hover:bg-white/10"
            >
              {item.label}
            </Link>
          ))}
        </nav>
        <button
          onClick={handleLogout}
          className="absolute bottom-6 left-2 rounded px-3 py-2 text-sm text-white/70 hover:bg-white/10"
        >
          Sign out
        </button>
      </aside>
      <main className="flex-1 bg-[#f5f7fa] p-8">{children}</main>
    </div>
  );
}
