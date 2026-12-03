---
version: alpha
name: Forgehand Growth Engine
description: A dark, productivity-focused desktop interface for business strategy generation and growth automation — inspired by Catppuccin Mocha and the Hermes desktop experience.
colors:
  background: "#181825"
  surface: "#1e1e2e"
  overlay: "#313244"
  primary: "#cdd6f4"
  subtext: "#a6adc8"
  accent: "#cba6f7"
  warning: "#fab387"
  error: "#f38ba8"
  success: "#a6e3a1"
  on-primary: "#181825"
  on-accent: "#181825"
  on-warning: "#181825"
  on-error: "#181825"
typography:
  display:
    fontFamily: "Sans Serif"
    fontSize: 2rem
    fontWeight: 700
    lineHeight: 1.1
    letterSpacing: "-0.02em"
  title:
    fontFamily: "Sans Serif"
    fontSize: 1.5rem
    fontWeight: 600
    lineHeight: 1.2
  body-lg:
    fontFamily: "Sans Serif"
    fontSize: 1.125rem
    lineHeight: 1.5
  body-md:
    fontFamily: "Sans Serif"
    fontSize: 1rem
    lineHeight: 1.5
  body-sm:
    fontFamily: "Sans Serif"
    fontSize: 0.875rem
    lineHeight: 1.4
  label-caps:
    fontFamily: "Sans Serif"
    fontSize: 0.75rem
    fontWeight: 600
    letterSpacing: "0.08em"
rounded:
  sm: 4px
  md: 8px
  lg: 16px
  full: 9999px
spacing:
  xs: 4px
  sm: 8px
  md: 16px
  lg: 24px
  xl: 48px
components:
  button-primary:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.on-accent}"
    rounded: "{rounded.sm}"
    padding: 12px 24px
    typography: "{typography.body-md}"
  button-primary-hover:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.accent}"
    rounded: "{rounded.sm}"
    padding: 12px 24px
    typography: "{typography.body-md}"
  button-secondary:
    backgroundColor: "{colors.warning}"
    textColor: "{colors.on-warning}"
    rounded: "{rounded.sm}"
    padding: 10px 20px
    typography: "{typography.body-md}"
  button-secondary-hover:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.warning}"
    rounded: "{rounded.sm}"
    padding: 10px 20px
    typography: "{typography.body-md}"
  button-destructive:
    backgroundColor: "{colors.error}"
    textColor: "{colors.on-error}"
    rounded: "{rounded.sm}"
    padding: 12px 24px
    typography: "{typography.body-md}"
  button-destructive-hover:
    backgroundColor: "#e87979"
    textColor: "{colors.on-error}"
    rounded: "{rounded.sm}"
    padding: 12px 24px
    typography: "{typography.body-md}"
  input-field:
    backgroundColor: "{colors.overlay}"
    textColor: "{colors.primary}"
    rounded: "{rounded.sm}"
    padding: 10px 14px
    typography: "{typography.body-md}"
  input-field-placeholder:
    backgroundColor: "{colors.overlay}"
    textColor: "{colors.subtext}"
    rounded: "{rounded.sm}"
    padding: 10px 14px
    typography: "{typography.body-md}"
  input-field-focus:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.primary}"
    rounded: "{rounded.sm}"
    padding: 10px 14px
    typography: "{typography.body-md}"
  sidebar:
    backgroundColor: "{colors.background}"
    textColor: "{colors.primary}"
    rounded: "0"
    padding: 0
  header:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.primary}"
    rounded: "0"
    padding: 20px
  card:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.primary}"
    rounded: "{rounded.md}"
    padding: 24px
  list-item:
    backgroundColor: "transparent"
    textColor: "{colors.primary}"
    rounded: "{rounded.sm}"
    padding: 12px
  list-item-hover:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.primary}"
    rounded: "{rounded.sm}"
    padding: 12px
  status-available:
    backgroundColor: "{colors.success}"
    textColor: "{colors.background}"
    rounded: "{rounded.full}"
    padding: 4px 12px
    typography: "{typography.label-caps}"
  avatar:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.on-accent}"
    rounded: "{rounded.full}"
    size: 40px
---

## Overview

Forgehand Growth Engine is a desktop application for business strategy generation, niche research, and automated growth execution. Its visual identity draws from **Catppuccin Mocha** — a warm, high-contrast dark theme — to create a focused, low-fatigue environment for long work sessions. The interface mirrors the **Hermes desktop experience**: clean, responsive, and purpose-driven, where every interaction feels deliberate and every pixel serves a function.

The design prioritizes **information density without clutter**, using subtle elevation (surface vs. overlay vs. background) rather than shadows to create hierarchy. Color is used sparingly and semantically: **accent (mauve)** for primary actions, **warning (peach)** for secondary/destructive actions, **success (green)** for available states, and **error (red)** for unavailable or dangerous states.

## Colors

- **Background (#181825):** Base canvas — deepest layer, used for main window and sidebar.
- **Surface (#1e1e2e):** Elevated surfaces — headers, cards, modals, dropdowns.
- **Overlay (#313244):** Interactive surfaces — input fields, hovered list items, button backgrounds (secondary).
- **Text (#cdd6f4):** Primary content — headings, body text, high-emphasis labels.
- **Subtext (#a6adc8):** Supporting content — descriptions, metadata, placeholder text.
- **Accent (#cba6f7):** Primary interaction driver — main CTAs, links, selected states, brand moments. Use sparingly to preserve signal.
- **Warning (#fab387):** Secondary actions, cautions, "Run Healer" — high visibility without alarm.
- **Error (#f38ba8):** Destructive actions, unavailable states, errors.
- **Success (#a6e3a1):** Available/positive states, completed checks, confirmations.

All foreground/background pairs meet WCAG AA (4.5:1) contrast.

## Typography

**Sans Serif** (system UI font stack) for everything — no web fonts, no loading delays, native rendering on every platform. Hierarchy is carried by **weight, size, and letter-spacing**, not font family.

- **Display (2rem, 700, tight):** Page titles, empty states, major landmarks.
- **Title (1.5rem, 600):** Section headers, card titles, sidebar section labels.
- **Body-lg (1.125rem):** Important body copy, onboarding text.
- **Body-md (1rem):** Default UI text — labels, button text, list items.
- **Body-sm (0.875rem):** Metadata, timestamps, helper text.
- **Label-caps (0.75rem, 600, wide):** Badges, chips, keyboard shortcuts, version tags.

## Layout

Spacing follows a **4px baseline grid** (`xs=4, sm=8, md=16, lg=24, xl=48`). 
- **xs/sm:** Intra-component padding, icon gaps.
- **md:** Standard component padding, vertical rhythm between related elements.
- **lg:** Inter-component gaps, section breaks within a view.
- **xl:** Major view transitions, page-level margins.

The main window uses a **split-view layout**: fixed-width sidebar (280–400px) + flexible content area. Header is fixed at 60px. No horizontal scrolling at ≥1024px viewport width.

## Shapes

- **sm (4px):** Buttons, inputs, list items, badges — most interactive elements.
- **md (8px):** Cards, modals, dropdowns, panels — grouped content containers.
- **lg (16px):** Large cards, onboarding steps, feature callouts.
- **full (9999px):** Avatars, status pills, progress rings — fully rounded.

No shadows by default. Elevation is expressed through **background color layering** (background → surface → overlay).

## Components

- **button-primary:** The single high-emphasis action per screen (e.g., "Run Health Check"). Accent background, dark text. Hover inverts to light background + accent text.
- **button-secondary:** Toolbar actions, "Run Healer" in header. Overlay background, text foreground. Hover lifts to surface.
- **button-destructive:** Delete, remove, irreversible actions. Error background, dark text.
- **input-field:** Search, filters, forms. Overlay background, dark text. Focus lifts to surface with subtle ring (handled in QML).
- **sidebar:** Full-height left panel. Background base, no radius, hairline right border (overlay).
- **header:** Fixed top bar. Surface background, hairline bottom border (overlay).
- **card:** Default content container in main area. Surface background, md radius, md padding.
- **list-item:** Niche rows, selectable rows. Transparent base, sm radius, sm padding. Hover → surface.
- **avatar:** Niche initials in sidebar list. Accent background, dark text, full radius, 40px square.

## Do's and Don'ts

- **Do** use token references (`{colors.accent}`) in component definitions — single source of truth.
- **Do** respect the 4px baseline — all padding, margins, gaps, sizes snap to it.
- **Do** use semantic colors (warning for "Run Healer", success for "Available") — never raw hex in QML.
- **Don't** introduce new colors — extend the palette in DESIGN.md first, then regenerate tokens.
- **Don't** nest component variants — `button-primary-hover` is a sibling key, not a child.
- **Don't** use shadows for elevation — use surface/overlay/background layering.
- **Don't** hardcode font families in QML — reference `{typography.body-md}` etc.