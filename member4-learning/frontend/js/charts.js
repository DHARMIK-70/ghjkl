/** Managed Chart.js lifecycle wrapper so charts cleanly dispose on unmount or rerender. */

const activeCharts = new Map();

export function renderChart(canvasId, config) {
  const canvas = document.getElementById(canvasId);
  if (!canvas || typeof window.Chart === "undefined") {
    return null;
  }
  if (activeCharts.has(canvasId)) {
    try {
      activeCharts.get(canvasId).destroy();
    } catch {
      // Ignore cleanup errors
    }
    activeCharts.delete(canvasId);
  }
  const chart = new window.Chart(canvas.getContext("2d"), config);
  activeCharts.set(canvasId, chart);
  return chart;
}

export function destroyAllCharts() {
  for (const chart of activeCharts.values()) {
    try {
      chart.destroy();
    } catch {
      // Ignore cleanup errors
    }
  }
  activeCharts.clear();
}

export const SM_PALETTE = {
  darkGreen: "#103D36",
  primaryGreen: "#13765E",
  accentLime: "#BFF580",
  softGreen: "#E4F2EA",
  info: "#2563EB",
  warning: "#D97706",
  negative: "#DC2626",
  muted: "#526762",
};
