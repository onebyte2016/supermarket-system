"use client";

import { useEffect, useState } from "react";
import AppShell from "@/components/AppShell";
import { apiFetch } from "@/lib/api";

type ConsolidatedRow = { base_code: string; name: string; type: string; balance: string };
type Branch = { id: number; code: string; name: string; is_warehouse: boolean };

export default function DashboardPage() {
  const [consolidated, setConsolidated] = useState<ConsolidatedRow[]>([]);
  const [branches, setBranches] = useState<Branch[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function load() {
      try {
        const [tb, br] = await Promise.all([
          apiFetch("/ledger/reports/trial-balance/"),
          apiFetch("/branches/"),
        ]);
        setConsolidated(tb.consolidated || []);
        setBranches(br.results || br || []);
      } catch (err) {
        setError("Could not load dashboard data. Is the backend running and are you signed in?");
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  const revenue = consolidated.find((r) => r.base_code === "4000");
  const cogs = consolidated.find((r) => r.base_code === "5000");
  const wastage = consolidated.find((r) => r.base_code === "5100");
  const cash = consolidated.find((r) => r.base_code === "1010");

  return (
    <AppShell>
      <h1 className="mb-6 text-2xl font-semibold text-navy">Chain-Wide Dashboard</h1>

      {loading && <p className="text-gray-500">Loading…</p>}
      {error && <p className="text-red-600">{error}</p>}

      {!loading && !error && (
        <>
          <div className="mb-8 grid grid-cols-2 gap-4 md:grid-cols-4">
            <StatCard label="Sales Revenue" value={revenue?.balance} />
            <StatCard label="Cost of Goods Sold" value={cogs?.balance} />
            <StatCard label="Wastage & Shrinkage" value={wastage?.balance} />
            <StatCard label="Cash on Hand" value={cash?.balance} />
          </div>

          <h2 className="mb-3 text-lg font-medium text-navy">Branches</h2>
          <div className="overflow-hidden rounded-lg bg-white shadow">
            <table className="w-full text-left text-sm">
              <thead className="bg-gray-100 text-gray-600">
                <tr>
                  <th className="px-4 py-3">Code</th>
                  <th className="px-4 py-3">Name</th>
                  <th className="px-4 py-3">Type</th>
                </tr>
              </thead>
              <tbody>
                {branches.map((b) => (
                  <tr key={b.id} className="border-t">
                    <td className="px-4 py-3">{b.code}</td>
                    <td className="px-4 py-3">{b.name}</td>
                    <td className="px-4 py-3">{b.is_warehouse ? "Warehouse" : "Retail Store"}</td>
                  </tr>
                ))}
                {branches.length === 0 && (
                  <tr>
                    <td colSpan={3} className="px-4 py-6 text-center text-gray-400">
                      No branches yet — add one in the Django admin.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>

          <h2 className="mb-3 mt-8 text-lg font-medium text-navy">Consolidated Trial Balance</h2>
          <div className="overflow-hidden rounded-lg bg-white shadow">
            <table className="w-full text-left text-sm">
              <thead className="bg-gray-100 text-gray-600">
                <tr>
                  <th className="px-4 py-3">Code</th>
                  <th className="px-4 py-3">Account</th>
                  <th className="px-4 py-3">Type</th>
                  <th className="px-4 py-3 text-right">Balance</th>
                </tr>
              </thead>
              <tbody>
                {consolidated.map((row) => (
                  <tr key={row.base_code} className="border-t">
                    <td className="px-4 py-3">{row.base_code}</td>
                    <td className="px-4 py-3">{row.name}</td>
                    <td className="px-4 py-3">{row.type}</td>
                    <td className="px-4 py-3 text-right">{row.balance}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </AppShell>
  );
}

function StatCard({ label, value }: { label: string; value?: string }) {
  return (
    <div className="rounded-lg bg-white p-4 shadow">
      <p className="text-xs uppercase tracking-wide text-gray-500">{label}</p>
      <p className="mt-1 text-xl font-semibold text-navy">{value ?? "—"}</p>
    </div>
  );
}
