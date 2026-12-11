---
name: "FundMatch Institutional Design System"
description: "An authoritative, editorial deep-navy and crisp-white design system inspired by institutional banking and sovereign funding portals."
---

## Overview

FundMatch is an AI-powered government funding discovery platform for Indian startups. Its visual language draws from premier financial institutions, sovereign wealth portals, and editorial broadsheets—prioritizing clarity, institutional trust, and structural discipline over decorative startup tropes.

The interface operates strictly in **light mode** by default, pairing deep institutional navy (`#0B1F3A`) with crisp architectural white (`#FFFFFF`) and cool slate neutrals. Hierarchy is established through typographic scale, generous whitespace, and hairline `1px` rules rather than shadows, gradients, or rounded cards.

### Do's and Don'ts

- **Do** use crisp, minimal `1px` hairline borders (`outline-variant`) and tonal surface shifts (`surface-container-low`) to separate structured information.
- **Do** maintain strict editorial alignment on a 12-column grid with generous vertical breathing room.
- **Do** use `tabular-nums` for all funding amounts, scheme codes, deadlines, and step numbers.
- **Don't** include graphs, charts, or data visualizations.
- **Don't** use AI-generated illustrations, floating decorative elements, or abstract background blobs.
- **Don't** use purple gradients, glassmorphism (`backdrop-blur`), or drop shadows.
- **Don't** use excessive rounded corners on cards or containers; keep radii crisp (`2px`–`6px`).
- **Don't** include fake government emblems, seals, or any claim of official government affiliation.
- **Don't** add unnecessary animations or looping motion.

## Colors

The palette is anchored by deep institutional navy (`#0B1F3A`) and pure white (`#FFFFFF`), supported by cool slate-navy secondary tones and neutral grays for dense editorial readability.

```yaml
colors:
  light:
    primary: "#0B1F3A"
    on-primary: "#FFFFFF"
    primary-container: "#1F314D"
    on-primary-container: "#ECF1FF"
    secondary: "#364764"
    on-secondary: "#FFFFFF"
    secondary-container: "#ECF1FF"
    on-secondary-container: "#1F314D"
    tertiary: "#613F20"
    on-tertiary: "#FFFFFF"
    tertiary-container: "#FFEEE2"
    on-tertiary-container: "#47290C"
    error: "#BA1A1A"
    on-error: "#FFFFFF"
    error-container: "#FFDAD6"
    on-error-container: "#93000A"
    background: "#FFFFFF"
    on-background: "#1B1B1E"
    surface: "#FFFFFF"
    surface-dim: "#E4E2E5"
    surface-bright: "#FFFFFF"
    surface-container-lowest: "#FFFFFF"
    surface-container-low: "#F5F7FA"
    surface-container: "#EFF0F9"
    surface-container-high: "#E4E2E5"
    surface-container-highest: "#DBD9DC"
    on-surface: "#0B1F3A"
    surface-variant: "#E1E2EA"
    on-surface-variant: "#44474D"
    outline: "#75777E"
    outline-variant: "#C4C6CE"
    inverse-surface: "#0B1F3A"
    inverse-on-surface: "#FFFFFF"
    inverse-primary: "#B5C7EA"
  dark:
    primary: "#B5C7EA"
    on-primary: "#1F314D"
    primary-container: "#0B1F3A"
    on-primary-container: "#ECF1FF"
    secondary: "#C0C6D6"
    on-secondary: "#2A313C"
    secondary-container: "#414754"
    on-secondary-container: "#DCE2F2"
    tertiary: "#EEBD94"
    on-tertiary: "#47290C"
    tertiary-container: "#321800"
    on-tertiary-container: "#FFDCC1"
    error: "#FFB4AB"
    on-error: "#690005"
    error-container: "#93000A"
    on-error-container: "#FFDAD6"
    background: "#0B1F3A"
    on-background: "#F5F7FA"
    surface: "#0B1F3A"
    surface-dim: "#071C36"
    surface-bright: "#1F314D"
    surface-container-lowest: "#071C36"
    surface-container-low: "#122744"
    surface-container: "#1F314D"
    surface-container-high: "#2A3D5C"
    surface-container-highest: "#364764"
    on-surface: "#FFFFFF"
    surface-variant: "#364764"
    on-surface-variant: "#C4C6CE"
    outline: "#8E9098"
    outline-variant: "#44474D"
    inverse-surface: "#FFFFFF"
    inverse-on-surface: "#0B1F3A"
    inverse-primary: "#0B1F3A"
```

## Typography

A three-role editorial pairing balances institutional gravitas with scannable clarity: **Gelasio** (transitional serif) for authoritative display and section headlines, **Lato** (humanist sans-serif) for body copy, navigation, and interface labels, and **Red Hat Mono** for step indices, scheme identifiers, and tabular financial figures.

```yaml
typography:
  display-lg:
    fontFamily: "Gelasio"
    fontSize: 52px
    fontWeight: 600
    lineHeight: 60px
    letterSpacing: -0.75px
  display-lg-mobile:
    fontFamily: "Gelasio"
    fontSize: 32px
    fontWeight: 600
    lineHeight: 38px
    letterSpacing: -0.5px
  display-md:
    fontFamily: "Gelasio"
    fontSize: 40px
    fontWeight: 600
    lineHeight: 48px
    letterSpacing: -0.5px
  display-md-mobile:
    fontFamily: "Gelasio"
    fontSize: 28px
    fontWeight: 600
    lineHeight: 34px
    letterSpacing: -0.25px
  headline-lg:
    fontFamily: "Gelasio"
    fontSize: 32px
    fontWeight: 600
    lineHeight: 40px
    letterSpacing: -0.25px
  headline-md:
    fontFamily: "Gelasio"
    fontSize: 24px
    fontWeight: 600
    lineHeight: 32px
    letterSpacing: -0.15px
  headline-sm:
    fontFamily: "Lato"
    fontSize: 20px
    fontWeight: 700
    lineHeight: 28px
    letterSpacing: 0px
  title-lg:
    fontFamily: "Lato"
    fontSize: 18px
    fontWeight: 700
    lineHeight: 26px
    letterSpacing: 0px
  title-md:
    fontFamily: "Lato"
    fontSize: 16px
    fontWeight: 700
    lineHeight: 24px
    letterSpacing: 0.1px
  body-lg:
    fontFamily: "Lato"
    fontSize: 18px
    fontWeight: 400
    lineHeight: 28px
    letterSpacing: 0px
  body-md:
    fontFamily: "Lato"
    fontSize: 16px
    fontWeight: 400
    lineHeight: 24px
    letterSpacing: 0px
  body-sm:
    fontFamily: "Lato"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 20px
    letterSpacing: 0.1px
  label-lg:
    fontFamily: "Lato"
    fontSize: 14px
    fontWeight: 700
    lineHeight: 20px
    letterSpacing: 0.25px
  label-md:
    fontFamily: "Lato"
    fontSize: 12px
    fontWeight: 700
    lineHeight: 16px
    letterSpacing: 0.5px
  label-sm:
    fontFamily: "Red Hat Mono"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 16px
    letterSpacing: 0.5px
  mono-md:
    fontFamily: "Red Hat Mono"
    fontSize: 14px
    fontWeight: 500
    lineHeight: 20px
    letterSpacing: 0px
```

## Layout & Spacing

Desktop layouts use a centered **Fixed-Max-Width 12-Column Grid** (`max-w-7xl` / `1280px`) with `32px` horizontal page padding on desktop (`20px` on mobile) and `24px`–`32px` column gutters. Vertical rhythm is structured around generous `64px`–`96px` section breaks, separated by full-bleed tonal bands or crisp `1px` horizontal rules.

```yaml
spacing:
  gutter-xs: 4px
  gutter-sm: 8px
  gutter-md: 16px
  gutter-lg: 24px
  gutter-xl: 32px
  section-sm: 48px
  section-md: 64px
  section-lg: 96px
  page-margin: 32px
```

## Elevation & Depth

FundMatch uses a **Flat Architectural & Hairline Border** strategy. Depth is communicated strictly through surface contrast (crisp `#FFFFFF` alternating with `#F5F7FA` and deep `#0B1F3A` institutional bands) and `1px` `outline-variant` (`#C4C6CE`) dividers. Drop shadows, ambient glows, and backdrop blurs are prohibited.

## Shapes

Corners are sharp and disciplined, reflecting financial and legal documentation rather than consumer SaaS cards. Primary buttons and structured containers use `4px` (`DEFAULT`), tags and table cells use `2px` (`sm`), and pill badges are avoided in favor of rectangular institutional tags.

```yaml
rounded:
  none: 0px
  sm: 2px
  DEFAULT: 4px
  md: 6px
  lg: 8px
  full: 9999px
```

## Motion & Micro-interaction

Interactions are crisp, immediate, and restrained. Only color, opacity, and subtle underline or border transitions occur on hover and focus. Nothing loops, bounces, floats, or animates on scroll.

```yaml
motion:
  state-change:
    duration: 120ms
    delay: 0ms
    timingFunction: ease-out
  surface-enter:
    duration: 180ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
```

## Voice & Content Strategy

- **Tone of voice:** Authoritative, transparent, and precise. Write like a senior institutional advisor—clear, factual, and free of startup hype ("Reimagine", "Revolutionize", "Supercharge").
- **Capitalisation:** Title Case for major headings, navigation items, and button labels; Sentence case for descriptions, table cells, and body copy.
- **Terminology:** Consistently use "Funding Schemes" (not "grants/deals"), "Eligibility Evaluation", "Startup Profile", and "Funding Proposal".
- **Disclaimer clarity:** Clearly state that FundMatch is an independent AI-powered discovery and proposal-preparation platform and is not affiliated with, endorsed by, or an official portal of the Government of India.
- **Numbers & Currency:** Use Indian Rupee formatting (`₹50 Lakhs`, `₹2 Crore`, `₹5 Crore`) with `tabular-nums`.

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Table** → `@components/table.html` — `table-standard`, `table-interactive`, `table-selectable`
- **Typography** → `@components/typography.html` — `typography-display`, `typography-body`, `typography-label`
