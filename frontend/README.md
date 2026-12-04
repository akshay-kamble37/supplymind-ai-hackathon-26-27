# SupplyMind Next.js workspace
Next.js 16 / React 19 / TypeScript. The server rewrites API calls to the existing Render backend, keeping browser cookies same-origin. No database or LLM secrets belong in this project.
Local: npm install; npm run dev. Set SUPPLYMIND_BACKEND_URL to the local or hosted backend origin.
Vercel: root directory frontend; framework Next.js; Node 22+; set SUPPLYMIND_BACKEND_URL to the Render origin.
Scope: dashboard, authentication, organization selection, master records, recovery approvals/execution, workflow queue, evidence, notifications and governed action tools. Advanced forms remain available in Render. English/Hindi/Marathi partial navigation translation; remaining locale choices record preference and fall back to English. Not a complete localized or production-certified release. Build and browser integration require verification.
