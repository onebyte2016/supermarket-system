import Link from "next/link";

export default function Home() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center gap-6 px-6 text-center">
      <h1 className="text-3xl font-bold text-navy">Supermarket Chain Platform</h1>
      <p className="max-w-md text-gray-600">
        Multi-branch inventory, point-of-sale, and a fully custom double-entry
        accounting ledger.
      </p>
      <div className="flex gap-4">
        <Link href="/login" className="rounded bg-accent px-5 py-2 text-white hover:opacity-90">
          Sign in
        </Link>
      </div>
    </main>
  );
}
