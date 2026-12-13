import { expect, test } from "@playwright/test";
import { formatCurrency, formatDateTime } from "../src/lib/formatters";
import { getStoreAvailability } from "../src/lib/store-schedule";

test("formatCurrency normalizes symbols and handles malformed currencies safely", () => {
  expect(formatCurrency(120, "₹ ")).toContain("120");
  expect(formatCurrency(120, "Rs.")).toContain("120");
  expect(formatCurrency(120, "inr")).toContain("120");
  expect(formatCurrency(42.5, "$", "en-US")).toBe("$42.50");
  expect(formatCurrency(15, "INVALID", "en-IN")).toContain("15");
  expect(formatCurrency(Number.NaN, "USD", "en-US")).toBe("$0.00");
});

test("formatDateTime falls back cleanly on blank or invalid timezones", () => {
  const formatted = formatDateTime("2026-07-11T10:30:00Z", "Mars/Colony", "en-US");
  expect(formatted).not.toBe("—");
  expect(formatDateTime("2026-07-11T10:30:00Z", "", "en-US")).not.toBe("—");
  expect(formatDateTime("not-a-date", "UTC")).toBe("—");
});

test("getStoreAvailability falls back safely when timezone is invalid", () => {
  const status = getStoreAvailability(
    {
      id: "biz-invalid-tz",
      is_active: true,
      timezone: "Mars/Colony",
      opening_time: "00:00",
      closing_time: "23:59",
      store_schedule: { enabled: false },
    },
    new Date("2026-07-11T12:00:00Z")
  );
  expect(status.isOpen).toBe(true);
});
