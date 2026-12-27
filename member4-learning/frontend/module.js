/**
 * SmartMoney Member 4 Learning & Calculation Frontend Module
 * Exports mount(container, context) and unmount() for Member 1 shell integration.
 */

import { destroyAllCharts } from "./js/charts.js";
import { renderCalculatorsView } from "./js/calculators.js";
import { escapeHtml, t } from "./js/formatters.js";
import { renderLearnView } from "./js/learn.js";
import { renderQuizView } from "./js/quiz.js";
import { renderScoreView } from "./js/score.js";
import { renderSimulatorView } from "./js/simulator.js";

const MODULE_BASE_URL = new URL(".", import.meta.url).href;

let activeContainer = null;
let activeAbortController = null;
let activeUnsubLanguage = null;
let extraCleanups = [];

function ensureModuleStylesheet() {
  const id = "sm-learn-module-css";
  if (document.getElementById(id)) return;
  const link = document.createElement("link");
  link.id = id;
  link.rel = "stylesheet";
  link.href = new URL("module.css", MODULE_BASE_URL).href;
  document.head.appendChild(link);
}

async function loadDictionary(language) {
  const lang = ["en", "hi", "gu"].includes(language) ? language : "en";
  try {
    const resp = await fetch(new URL(`i18n/${lang}.json`, MODULE_BASE_URL).href);
    if (resp.ok) return await resp.json();
  } catch {
    // Fallback to English below
  }
  if (lang !== "en") {
    try {
      const enResp = await fetch(new URL("i18n/en.json", MODULE_BASE_URL).href);
      if (enResp.ok) return await enResp.json();
    } catch {
      // Ignore
    }
  }
  return {};
}

function parseRoute() {
  const pathname = window.location.pathname || "/calculators";
  const search = window.location.search || "";
  const query = new URLSearchParams(search);

  // Support hash routing in standalone mode if pathname points to standalone.html
  const effectivePath =
    pathname.endsWith(".html") && window.location.hash
      ? window.location.hash.replace(/^#/, "").split("?")[0]
      : pathname;
  const hashQueryStr =
    pathname.endsWith(".html") && window.location.hash.includes("?")
      ? window.location.hash.split("?")[1]
      : "";
  const mergedQuery = hashQueryStr ? new URLSearchParams(hashQueryStr) : query;

  const segments = effectivePath.split("/").filter(Boolean);
  const root = segments[0] || "calculators";
  const param = segments[1] ? decodeURIComponent(segments[1]) : null;

  return { root, param, query: mergedQuery, fullPath: effectivePath };
}

function buildFallbackApiFetch() {
  return async (url, options = {}) => {
    const resp = await fetch(url, {
      ...options,
      headers: {
        "Content-Type": "application/json",
        ...(options.headers || {}),
      },
    });
    const json = await resp.json().catch(() => ({}));
    if (!resp.ok || json.success === false) {
      const err = new Error(json?.error?.message || `HTTP ${resp.status}`);
      err.status = resp.status;
      err.code = json?.error?.code || "REQUEST_FAILED";
      throw err;
    }
    return json;
  };
}

async function renderCurrentRoute(container, rawContext) {
  if (!container) return;
  destroyAllCharts();
  extraCleanups.forEach((fn) => {
    try {
      fn();
    } catch {
      // Ignore cleanup errors
    }
  });
  extraCleanups = [];

  if (activeAbortController) {
    activeAbortController.abort();
  }
  activeAbortController = new AbortController();

  const language = rawContext.language || "en";
  const dict = await loadDictionary(language);
  const routeInfo = parseRoute();

  const ctx = {
    user: rawContext.user || null,
    language,
    theme: rawContext.theme || "light",
    apiBase: rawContext.apiBase || {
      core: "http://localhost:8000/api/v1/core",
      ai: "http://localhost:8001/api/v1/ai",
      market: "http://localhost:8002/api/v1/market",
      learning: "http://localhost:8003/api/v1/learning",
    },
    navigate: rawContext.navigate || ((p) => {
      window.history.pushState({}, "", p);
      renderCurrentRoute(container, rawContext);
    }),
    notify: rawContext.notify || ((msg) => console.info("[SmartMoney Learning]", msg)),
    apiFetch: rawContext.apiFetch || buildFallbackApiFetch(),
    openChat: rawContext.openChat || (() => {}),
    dict,
    signal: activeAbortController.signal,
    registerCleanup: (fn) => extraCleanups.push(fn),
  };

  container.innerHTML = "";
  const rootEl = document.createElement("div");
  rootEl.className = "sm-learn-root";

  // Compact in-module section switcher for quick cross-navigation inside Member 4 routes
  const navBar = document.createElement("div");
  navBar.className = "sm-learn-subnav";
  navBar.style.marginBottom = "18px";
  const sections = [
    { key: "calculators", path: "/calculators", label: t(dict, "nav.calculators", "Calculators") },
    { key: "simulator", path: "/simulator", label: t(dict, "nav.simulator", "Simulator & Stress Test") },
    { key: "learn", path: "/learn", label: t(dict, "nav.learn", "Learning Zone") },
    { key: "quiz", path: "/quiz", label: t(dict, "nav.quiz", "Quizzes") },
    { key: "knowledge-score", path: "/knowledge-score", label: t(dict, "nav.score", "Knowledge Score") },
  ];
  navBar.innerHTML = sections
    .map(
      (s) =>
        `<button type="button" class="sm-learn-btn ${routeInfo.root === s.key ? "sm-learn-btn-primary" : "sm-learn-btn-ghost"} sm-learn-btn-sm" data-sm-m4-nav="${s.path}">${escapeHtml(s.label)}</button>`
    )
    .join("");
  navBar.querySelectorAll("[data-sm-m4-nav]").forEach((btn) => {
    btn.addEventListener("click", () => ctx.navigate(btn.dataset.smM4Nav));
  });

  const viewBody = document.createElement("div");
  rootEl.appendChild(navBar);
  rootEl.appendChild(viewBody);
  container.appendChild(rootEl);

  if (routeInfo.root === "simulator") {
    await renderSimulatorView(viewBody, ctx, routeInfo);
  } else if (routeInfo.root === "learn") {
    await renderLearnView(viewBody, ctx, routeInfo);
  } else if (routeInfo.root === "quiz") {
    await renderQuizView(viewBody, ctx, routeInfo);
  } else if (routeInfo.root === "knowledge-score") {
    await renderScoreView(viewBody, ctx, routeInfo);
  } else {
    await renderCalculatorsView(viewBody, ctx, routeInfo);
  }
}

export async function mount(container, context = {}) {
  unmount();
  ensureModuleStylesheet();
  activeContainer = container;
  const mutableContext = { ...context };

  if (typeof context.onLanguageChange === "function") {
    activeUnsubLanguage = context.onLanguageChange((newLang) => {
      mutableContext.language = newLang;
      renderCurrentRoute(activeContainer, mutableContext);
    });
  }

  await renderCurrentRoute(activeContainer, mutableContext);
}

export function unmount() {
  destroyAllCharts();
  extraCleanups.forEach((fn) => {
    try {
      fn();
    } catch {
      // Ignore
    }
  });
  extraCleanups = [];

  if (activeAbortController) {
    activeAbortController.abort();
    activeAbortController = null;
  }
  if (typeof activeUnsubLanguage === "function") {
    try {
      activeUnsubLanguage();
    } catch {
      // Ignore
    }
    activeUnsubLanguage = null;
  }
  if (activeContainer) {
    activeContainer.innerHTML = "";
    activeContainer = null;
  }
}
