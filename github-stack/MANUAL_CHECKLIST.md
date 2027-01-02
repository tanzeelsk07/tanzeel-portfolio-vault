# Manual Finishing Checklist — Vercel & GitHub (`tanzeelsk07`)

Complete these UI-only actions once `python3 scripts/publish_github_stack.py --execute` finishes:

## 1. Vercel Deployment & Custom Domain
- [ ] Import `tanzeelsk07/tanzeel-portfolio-vault` in Vercel.
- [ ] Verify Project Settings:
  - **Framework Preset:** `Other`
  - **Build Command:** `node scripts/build_vercel.mjs`
  - **Output Directory:** `dist`
  - **Install Command:** *(leave blank — zero npm deps)*
- [ ] Confirm all routes return HTTP `200`: `/`, `/repo`, `/resume`, `/workbenches/upi`, `/workbenches/json-healer`, `/workbenches/rag-auditor`, `/workbenches/wcag-studio`, `/workbenches/ai-eval`, `/workbenches/ecom-ops`, `/workbenches/ue5-qa`, plus custom `/404`.
- [ ] Attach custom domain (e.g., `tanzeelhussain.dev` or `.com`) under **Settings → Domains**, configure the DNS `A` / `CNAME` records shown by Vercel, and re-run `python3 scripts/publish_github_stack.py --vercel-url https://tanzeelhussain.dev --execute` to sync every repo homepage & badge.

## 2. Pin 6 Standalone Flagship & Suite Repos on `github.com/tanzeelsk07`
On your profile page, click **Customize your pins** and select these 6 standalone production repos:
1. `upi-expense-reconciler`
2. `json-schema-self-healer`
3. `rag-citation-policy-auditor`
4. `multilingual-ai-eval-annotation`
5. `ecommerce-ops-marketing-analytics`
6. `ue5-gamedev-qa-framework`

## 3. GitHub Profile Polish & Security
- [ ] **Bio:** `AI Trainer & Software Engineer · Python/FastAPI · LLM Eval · Fintech · Legal & EN/HI/MR NLP · UE5 QA`
- [ ] **Website:** `https://<YOUR_VERCEL_OR_CUSTOM_DOMAIN>`
- [ ] **Location:** `Delhi, India`
- [ ] **Social Links:** Add LinkedIn URL and email (`shaikhtanzeel21@gmail.com`).
- [ ] **Upload 8 Social Preview Banners (`Settings → General → Social preview`):**
  Upload each `1280x640` PNG from `github-stack/social-previews/<repo-name>.png` to its corresponding repository (`tanzeel-portfolio-vault` + all 7 standalone repos).
- [ ] **Enable Verified Commit Signatures:** Configure SSH commit signing (`git config --global gpg.format ssh`) and register your signing key under **Settings → SSH and GPG keys**.
- [ ] **Audit & Tidy Legacy Repos:** Run `python3 scripts/publish_github_stack.py --audit-existing` and archive or privatize any old clutter repositories directly in GitHub UI.
