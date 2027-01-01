window.TOKEN_STUDIO_PRESETS = {
  obsidian_game_hud: {
    label: "Obsidian Game HUD",
    tokens: {
      "bg-abyss": "#06090e",
      "bg-panel": "#0c131d",
      "bg-elevated": "#16202e",
      "fg-ivory": "#f6f1e7",
      "fg-stone": "#a8b2c2",
      "accent-brass": "#e8b86d",
      "accent-ember": "#ff6b35",
      "accent-cyan": "#5ce1e6",
      "status-danger": "#ff6b6b"
    },
    dtcg: {
      "$description": "Dark HUD and boss-arena token preset with high-contrast ivory text and brass/ember/cyan accents.",
      "surface": {
        "abyss": { "$value": "#06090e", "$type": "color" },
        "panel": { "$value": "#0c131d", "$type": "color" },
        "elevated": { "$value": "#16202e", "$type": "color" }
      },
      "text": {
        "primary": { "$value": "#f6f1e7", "$type": "color" },
        "muted": { "$value": "#a8b2c2", "$type": "color" }
      },
      "accent": {
        "brass": { "$value": "#e8b86d", "$type": "color" },
        "ember": { "$value": "#ff6b35", "$type": "color" },
        "cyan": { "$value": "#5ce1e6", "$type": "color" }
      },
      "semantic": {
        "focusRing": { "$value": "{accent.cyan}", "$type": "color" },
        "danger": { "$value": "#ff6b6b", "$type": "color" }
      }
    }
  },
  enterprise_saas_editorial: {
    label: "Enterprise SaaS Editorial",
    tokens: {
      "bg-canvas": "#f6f3ee",
      "bg-card": "#ffffff",
      "fg-ink": "#151921",
      "fg-muted": "#4b5563",
      "accent-cobalt": "#0b57d0",
      "status-ok": "#146c43",
      "status-warn": "#9a5b00",
      "status-fail": "#b42318"
    },
    dtcg: {
      "$description": "Light editorial SaaS theme using warm paper canvas and WCAG AA/AAA ink tokens.",
      "surface": {
        "canvas": { "$value": "#f6f3ee", "$type": "color" },
        "card": { "$value": "#ffffff", "$type": "color" }
      },
      "text": {
        "ink": { "$value": "#151921", "$type": "color" },
        "muted": { "$value": "#4b5563", "$type": "color" }
      },
      "action": {
        "primary": { "$value": "#0b57d0", "$type": "color" },
        "ok": { "$value": "#146c43", "$type": "color" },
        "warn": { "$value": "#9a5b00", "$type": "color" },
        "fail": { "$value": "#b42318", "$type": "color" }
      }
    }
  },
  cvd_safe_status_palette: {
    label: "CVD-Safe Status Palette",
    tokens: {
      "surface-dark": "#0a0f16",
      "status-info": "#0072b2",
      "status-ok": "#56b4e9",
      "status-warn": "#f0e442",
      "status-danger": "#d55e00",
      "status-accent": "#cc79a7"
    },
    dtcg: {
      "$description": "Luminance- and hue-separated status palette calibrated against Protanopia, Deuteranopia, and Tritanopia.",
      "surface": { "dark": { "$value": "#0a0f16", "$type": "color" } },
      "status": {
        "info": { "$value": "#0072b2", "$type": "color" },
        "ok": { "$value": "#56b4e9", "$type": "color" },
        "warn": { "$value": "#f0e442", "$type": "color" },
        "danger": { "$value": "#d55e00", "$type": "color" },
        "accent": { "$value": "#cc79a7", "$type": "color" }
      }
    }
  },
  error_and_refund_states: {
    label: "Error & Refund States",
    tokens: {
      "bg-panel": "#0c131d",
      "fg-body": "#f1f5f9",
      "state-pending": "#e8b86d",
      "state-processing": "#5ce1e6",
      "state-settled": "#4ade80",
      "state-failed": "#ff6b6b"
    },
    dtcg: {
      "$description": "Transactional error modal and refund settlement timeline state tokens.",
      "surface": { "panel": { "$value": "#0c131d", "$type": "color" } },
      "text": { "body": { "$value": "#f1f5f9", "$type": "color" } },
      "state": {
        "pending": { "$value": "#e8b86d", "$type": "color" },
        "processing": { "$value": "#5ce1e6", "$type": "color" },
        "settled": { "$value": "#4ade80", "$type": "color" },
        "failed": { "$value": "#ff6b6b", "$type": "color" }
      }
    }
  }
};
