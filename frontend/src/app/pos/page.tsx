"use client";

import { useEffect, useState } from "react";
import AppShell from "@/components/AppShell";
import { apiFetch } from "@/lib/api";

type Item = { id: number; sku: string; name: string; default_price: string; barcode: string };
type Till = { id: number; name: string; branch: number };
type TillSession = { id: number; till: number; is_open: boolean; opening_float: string };
type CartLine = { item: Item; quantity: number };

export default function PosPage() {
  const [items, setItems] = useState<Item[]>([]);
  const [tills, setTills] = useState<Till[]>([]);
  const [session, setSession] = useState<TillSession | null>(null);
  const [selectedTill, setSelectedTill] = useState<string>("");
  const [openingFloat, setOpeningFloat] = useState("0");
  const [cart, setCart] = useState<CartLine[]>([]);
  const [search, setSearch] = useState("");
  const [tender, setTender] = useState<"CASH" | "CARD" | "MOBILE">("CASH");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch("/inventory/items/").then((d) => setItems(d.results || d || [])).catch(() => {});
    apiFetch("/pos/tills/").then((d) => setTills(d.results || d || [])).catch(() => {});
    apiFetch("/pos/sessions/?is_open=true").then((d) => {
      const open = (d.results || d || [])[0];
      if (open) setSession(open);
    }).catch(() => {});
  }, []);

  async function openSession() {
    if (!selectedTill) return;
    try {
      const till = tills.find((t) => t.id === Number(selectedTill));
      const s = await apiFetch("/pos/sessions/", {
        method: "POST",
        body: JSON.stringify({
          till: Number(selectedTill),
          branch: till?.branch,
          opening_float: openingFloat,
        }),
      });
      setSession(s);
    } catch (err) {
      setError("Could not open till session.");
    }
  }

  async function closeSession() {
    if (!session) return;
    const closing = window.prompt("Counted closing cash amount:");
    if (closing === null) return;
    try {
      await apiFetch(`/pos/sessions/${session.id}/close/`, {
        method: "POST",
        body: JSON.stringify({ closing_float: closing }),
      });
      setSession(null);
      setMessage("Till session closed. Any cash variance has been posted to the ledger.");
    } catch (err) {
      setError("Could not close till session.");
    }
  }

  function addToCart(item: Item) {
    setCart((prev) => {
      const existing = prev.find((l) => l.item.id === item.id);
      if (existing) {
        return prev.map((l) => (l.item.id === item.id ? { ...l, quantity: l.quantity + 1 } : l));
      }
      return [...prev, { item, quantity: 1 }];
    });
  }

  function updateQuantity(itemId: number, quantity: number) {
    setCart((prev) => prev.map((l) => (l.item.id === itemId ? { ...l, quantity } : l)));
  }

  function removeLine(itemId: number) {
    setCart((prev) => prev.filter((l) => l.item.id !== itemId));
  }

  const total = cart.reduce((sum, l) => sum + l.quantity * parseFloat(l.item.default_price), 0);

  async function checkout() {
    if (!session || cart.length === 0) return;
    setError(null);
    try {
      const sale = await apiFetch("/pos/sales/", {
        method: "POST",
        body: JSON.stringify({
          branch: tills.find((t) => t.id === session.till)?.branch,
          till_session: session.id,
          lines: cart.map((l) => ({
            item: l.item.id,
            quantity: l.quantity,
            unit_price: l.item.default_price,
          })),
          payments: [{ tender_type: tender, amount: total.toFixed(2) }],
        }),
      });
      await apiFetch(`/pos/sales/${sale.id}/complete/`, { method: "POST" });
      setCart([]);
      setMessage(`Sale #${sale.id} completed — ledger updated.`);
    } catch (err) {
      setError("Checkout failed. Check stock levels and try again.");
    }
  }

  const filteredItems = items.filter(
    (i) =>
      i.name.toLowerCase().includes(search.toLowerCase()) ||
      i.barcode?.includes(search) ||
      i.sku.toLowerCase().includes(search.toLowerCase())
  );

  if (!session) {
    return (
      <AppShell>
        <h1 className="mb-6 text-2xl font-semibold text-navy">Open a Till Session</h1>
        <div className="max-w-sm rounded-lg bg-white p-6 shadow">
          <label className="mb-1 block text-sm text-gray-600">Till</label>
          <select
            value={selectedTill}
            onChange={(e) => setSelectedTill(e.target.value)}
            className="mb-4 w-full rounded border border-gray-300 px-3 py-2"
          >
            <option value="">Select a till…</option>
            {tills.map((t) => (
              <option key={t.id} value={t.id}>
                {t.name}
              </option>
            ))}
          </select>
          <label className="mb-1 block text-sm text-gray-600">Opening float</label>
          <input
            value={openingFloat}
            onChange={(e) => setOpeningFloat(e.target.value)}
            className="mb-4 w-full rounded border border-gray-300 px-3 py-2"
          />
          <button onClick={openSession} className="w-full rounded bg-accent py-2 text-white hover:opacity-90">
            Open Session
          </button>
          {error && <p className="mt-3 text-sm text-red-600">{error}</p>}
        </div>
      </AppShell>
    );
  }

  return (
    <AppShell>
      <div className="mb-6 flex items-center justify-between">
        <h1 className="text-2xl font-semibold text-navy">Point of Sale — Session #{session.id}</h1>
        <button onClick={closeSession} className="rounded border border-gray-300 px-4 py-2 text-sm hover:bg-gray-100">
          Cash up & close session
        </button>
      </div>

      {message && <p className="mb-4 rounded bg-green-50 px-4 py-2 text-sm text-green-700">{message}</p>}
      {error && <p className="mb-4 rounded bg-red-50 px-4 py-2 text-sm text-red-700">{error}</p>}

      <div className="grid grid-cols-1 gap-6 md:grid-cols-3">
        <div className="md:col-span-2">
          <input
            placeholder="Search item by name, SKU, or scan barcode…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="mb-3 w-full rounded border border-gray-300 px-3 py-2"
          />
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
            {filteredItems.map((item) => (
              <button
                key={item.id}
                onClick={() => addToCart(item)}
                className="rounded-lg bg-white p-4 text-left shadow hover:ring-2 hover:ring-accent"
              >
                <p className="font-medium">{item.name}</p>
                <p className="text-sm text-gray-500">{item.sku}</p>
                <p className="mt-1 font-semibold text-navy">{item.default_price}</p>
              </button>
            ))}
          </div>
        </div>

        <div className="rounded-lg bg-white p-4 shadow">
          <h2 className="mb-3 font-medium text-navy">Cart</h2>
          {cart.length === 0 && <p className="text-sm text-gray-400">No items yet — tap a product to add it.</p>}
          {cart.map((line) => (
            <div key={line.item.id} className="mb-2 flex items-center justify-between gap-2 text-sm">
              <span className="flex-1">{line.item.name}</span>
              <input
                type="number"
                min={1}
                value={line.quantity}
                onChange={(e) => updateQuantity(line.item.id, Number(e.target.value))}
                className="w-14 rounded border border-gray-300 px-1 py-1 text-center"
              />
              <span className="w-16 text-right">
                {(line.quantity * parseFloat(line.item.default_price)).toFixed(2)}
              </span>
              <button onClick={() => removeLine(line.item.id)} className="text-red-500">
                ×
              </button>
            </div>
          ))}

          <div className="mt-4 border-t pt-3">
            <div className="mb-3 flex justify-between font-semibold text-navy">
              <span>Total</span>
              <span>{total.toFixed(2)}</span>
            </div>
            <label className="mb-1 block text-sm text-gray-600">Payment method</label>
            <select
              value={tender}
              onChange={(e) => setTender(e.target.value as typeof tender)}
              className="mb-3 w-full rounded border border-gray-300 px-3 py-2"
            >
              <option value="CASH">Cash</option>
              <option value="CARD">Card</option>
              <option value="MOBILE">Mobile Money / Transfer</option>
            </select>
            <button
              onClick={checkout}
              disabled={cart.length === 0}
              className="w-full rounded bg-accent py-2 text-white hover:opacity-90 disabled:opacity-50"
            >
              Complete Sale
            </button>
          </div>
        </div>
      </div>
    </AppShell>
  );
}
