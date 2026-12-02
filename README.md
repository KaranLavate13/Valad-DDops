# Valad Infotech — DryDock Ops (`Valad-DDops`)

Commercial multi-tenant Maritime Drydocking ERP + CRM built to Valad's functional specification (`FR01–FR36`, `T01–T08`).

## Locked Architecture Rules
- **Single Language:** TypeScript (Next.js 16 App Router + PostgreSQL 18 / Supabase + Docker portability)
- **Zero Fictional Data in Live Workspace:** All real dashboards and KPIs start strictly at `0` or `null` with every tab and button working
- **Isolated Demo Sandbox:** Full fictional working data restricted exclusively to `/demo-sandbox`
- **URL Routing & Browser Rollback:** Dedicated URL per menu tab (`/home`, `/drydock/bids`, `/settings`, etc.) with clean Back/Forward navigation
- **Multi-Tenant Privacy & Customization:** Configurable customer workspaces, approval limits, and strict competing-yard isolation (`FR31–FR36`)