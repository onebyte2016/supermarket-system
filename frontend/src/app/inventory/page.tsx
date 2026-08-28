"use client";

import { useEffect, useState } from "react";
import AppShell from "@/components/AppShell";
import { apiFetch } from "@/lib/api";

type StockLevel = {
  id: number;
  item: number;
  item_name: string;
  branch: number;
  branch_code: string;
  quantity: string;
  average_cost: string;
};

type Branch = { id: number; code: string; name: string };

export default function InventoryPage() {
  const [stockLevels, setStockLevels] = useState<StockLevel[]>([]);
  const [branches, setBranches] = useState<Branch[]>([]);
  const [branchFilter, setBranchFilter] = useState<string>("");
  const [search, setSearch] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function load() {
      try {
        const [levels, br] = await Promise.all([
          apiFetch(`/inventory/stock-levels/${branchFilter ? `?branch=${branchFilter}` : ""}`),
          apiFetch("/branches/"),
        ]);
        setStockLevels(levels.results || levels || []);
        setBranches(br.results || br || []);
      } catch (err) {
        setError("Could not load inventory. Is the backend running and are you signed in?");
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [branchFilter]);

  const filtered = stockLevels.filter((s) =>
    s.item_name.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <AppShell>
      <h1 className="mb-6 text-2xl font-semibold text-navy">Inventory</h1>

      <div className="mb-4 flex flex-wrap gap-3">
        <input
          placeholder="Search item name…"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="w-64 rounded border border-gray-300 px-3 py-2 text-sm"
        />
        <select
          value={branchFilter}
          onChange={(e) => setBranchFilter(e.target.value)}
          className="rounded border border-gray-300 px-3 py-2 text-sm"
        >
          <option value="">All branches</option>
          {branches.map((b) => (
            <option key={b.id} value={b.id}>
              {b.code} — {b.name}
            </option>
          ))}
        </select>
      </div>

      {loading && <p className="text-gray-500">Loading…</p>}
      {error && <p className="text-red-600">{error}</p>}

      {!loading && !error && (
        <div className="overflow-hidden rounded-lg bg-white shadow">
          <table className="w-full text-left text-sm">
            <thead className="bg-gray-100 text-gray-600">
              <tr>
                <th className="px-4 py-3">Item</th>
                <th className="px-4 py-3">Branch</th>
                <th className="px-4 py-3 text-right">Quantity</th>
                <th className="px-4 py-3 text-right">Avg. Cost</th>
                <th className="px-4 py-3 text-right">Stock Value</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((s) => (
                <tr key={s.id} className="border-t">
                  <td className="px-4 py-3">{s.item_name}</td>
                  <td className="px-4 py-3">{s.branch_code}</td>
                  <td className="px-4 py-3 text-right">{s.quantity}</td>
                  <td className="px-4 py-3 text-right">{s.average_cost}</td>
                  <td className="px-4 py-3 text-right">
                    {(parseFloat(s.quantity) * parseFloat(s.average_cost)).toFixed(2)}
                  </td>
                </tr>
              ))}
              {filtered.length === 0 && (
                <tr>
                  <td colSpan={5} className="px-4 py-6 text-center text-gray-400">
                    No stock records found.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}
    </AppShell>
  );
}
