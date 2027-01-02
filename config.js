/* Centralized optional live FastAPI backend endpoints.
 * Leave any endpoint empty ("") to default to instant offline browser mode on Vercel.
 * Override locally via window.__API_OVERRIDES__ before loading this script if desired.
 */
window.PORTFOLIO_CONFIG = (() => {
  const defaults = {
    mode: "static-offline-first",
    githubProfileUrl: "https://github.com/tanzeelsk07",
    githubRepoBaseUrl: "https://github.com/tanzeelsk07/tanzeel-portfolio-vault/tree/main",
    contactEmail: "shaikhtanzeel21@gmail.com",
    apiBaseUrls: {
      upi: "",
      "json-healer": "",
      "rag-auditor": "",
      "wcag-studio": "",
      "ai-eval": "",
      "ecom-ops": "",
      "ue5-qa": "",
    },
    localDevPorts: {
      upi: 8001,
      "json-healer": 8002,
      "rag-auditor": 8003,
      "wcag-studio": 8004,
      "ai-eval": 8005,
      "ecom-ops": 8006,
      "ue5-qa": 8007,
    },
  };

  const overrides = window.__API_OVERRIDES__ || {};
  return {
    ...defaults,
    ...overrides,
    apiBaseUrls: { ...defaults.apiBaseUrls, ...(overrides.apiBaseUrls || {}) },
  };
})();
