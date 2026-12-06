import { expect, test } from "@playwright/test";
import { kioskFitScale } from "../src/lib/kiosk-fit";

const portrait = { width: 1080, height: 1920 };
const landscape = { width: 1920, height: 1080 };

test("portrait screen fits the smaller axis", () => {
  expect(kioskFitScale({ width: 540, height: 1920 }, portrait)).toBe(0.5);
  expect(kioskFitScale({ width: 1080, height: 960 }, portrait)).toBe(0.5);
});

test("landscape screen fits the smaller axis", () => {
  expect(kioskFitScale({ width: 960, height: 1080 }, landscape)).toBe(0.5);
});

test("an unmeasured height fits the width instead of collapsing to zero", () => {
  expect(kioskFitScale({ width: 540, height: 0 }, portrait)).toBe(0.5);
});

test("an unmeasured width fits the height", () => {
  expect(kioskFitScale({ width: 0, height: 960 }, portrait)).toBe(0.5);
});

test("returns zero only when nothing is measured", () => {
  expect(kioskFitScale({ width: 0, height: 0 }, portrait)).toBe(0);
});
