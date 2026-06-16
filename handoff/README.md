# Artifacts Page Handoff

Open `homepage-index.html` directly in a browser to review the standalone homepage and Artifacts page handoff files.

`artifacts-page.html` is generated from `src/app/components/ArtifactsHtml.ts`, so it includes the current Artifacts grid, briefing detail view, mission steps, summary, triggers, outputs, and edit-chat prototype without the outer scenario-review shell.

Homepage exports are generated from `src/app/components/transformHome.ts` and `src/imports/kaiya-home-redesign.html`. They include:

- `homepage.html` — Kaiya power-user home
- `homepage-non-kaiya.html` — non-Kaiya customer home with search and KPI cards
- `homepage-non-kaiya-empty.html` — non-Kaiya customer home before tracked metrics are selected
- `homepage-day0.html` — no data connected state
- `homepage-day1.html` — first connected-data state
- `homepage-architect.html` — onboarding flow

Regenerate after design edits with:

```sh
npm run export:handoff
```

Or regenerate only one area:

```sh
npm run export:home
npm run export:artifacts
```
