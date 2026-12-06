/**
 * Scale that fits a virtual kiosk screen inside a measured box.
 *
 * A box that reports zero on one axis (for example an auto-height parent) is fitted on the
 * other axis instead of collapsing the scale to 0, which would hide the kiosk entirely.
 * Returns 0 only when neither axis has been measured yet.
 */
export function kioskFitScale(available: { width: number; height: number }, screen: { width: number; height: number }): number {
  const byWidth = available.width > 0 ? available.width / screen.width : 0;
  const byHeight = available.height > 0 ? available.height / screen.height : 0;
  if (byWidth > 0 && byHeight > 0) return Math.min(byWidth, byHeight);
  return Math.max(byWidth, byHeight);
}
