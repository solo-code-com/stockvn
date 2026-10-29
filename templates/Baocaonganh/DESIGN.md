---
name: Institutional Terminal System
colors:
  surface: '#10141a'
  surface-dim: '#10141a'
  surface-bright: '#353940'
  surface-container-lowest: '#0a0e14'
  surface-container-low: '#181c22'
  surface-container: '#1c2026'
  surface-container-high: '#262a31'
  surface-container-highest: '#31353c'
  on-surface: '#dfe2eb'
  on-surface-variant: '#bbcabf'
  inverse-surface: '#dfe2eb'
  inverse-on-surface: '#2d3137'
  outline: '#86948a'
  outline-variant: '#3c4a42'
  surface-tint: '#4edea3'
  primary: '#4edea3'
  on-primary: '#003824'
  primary-container: '#10b981'
  on-primary-container: '#00422b'
  inverse-primary: '#006c49'
  secondary: '#7bd0ff'
  on-secondary: '#00354a'
  secondary-container: '#00a6e0'
  on-secondary-container: '#00374d'
  tertiary: '#ffb2b7'
  on-tertiary: '#67001b'
  tertiary-container: '#ff7886'
  on-tertiary-container: '#780021'
  error: '#ffb4ab'
  on-error: '#690005'
  error-container: '#93000a'
  on-error-container: '#ffdad6'
  primary-fixed: '#6ffbbe'
  primary-fixed-dim: '#4edea3'
  on-primary-fixed: '#002113'
  on-primary-fixed-variant: '#005236'
  secondary-fixed: '#c4e7ff'
  secondary-fixed-dim: '#7bd0ff'
  on-secondary-fixed: '#001e2c'
  on-secondary-fixed-variant: '#004c69'
  tertiary-fixed: '#ffdadb'
  tertiary-fixed-dim: '#ffb2b7'
  on-tertiary-fixed: '#40000d'
  on-tertiary-fixed-variant: '#92002a'
  background: '#10141a'
  on-background: '#dfe2eb'
  surface-variant: '#31353c'
typography:
  display-lg:
    fontFamily: Inter
    fontSize: 32px
    fontWeight: '600'
    lineHeight: 38px
    letterSpacing: -0.02em
  headline-lg:
    fontFamily: Inter
    fontSize: 24px
    fontWeight: '600'
    lineHeight: 30px
    letterSpacing: -0.015em
  headline-md:
    fontFamily: Inter
    fontSize: 18px
    fontWeight: '600'
    lineHeight: 24px
    letterSpacing: -0.01em
  headline-sm:
    fontFamily: Inter
    fontSize: 14px
    fontWeight: '600'
    lineHeight: 20px
    letterSpacing: 0em
  body-lg:
    fontFamily: JetBrains Mono
    fontSize: 14px
    fontWeight: '400'
    lineHeight: 20px
    letterSpacing: -0.01em
  body-md:
    fontFamily: JetBrains Mono
    fontSize: 12px
    fontWeight: '400'
    lineHeight: 16px
    letterSpacing: 0em
  body-sm:
    fontFamily: JetBrains Mono
    fontSize: 11px
    fontWeight: '400'
    lineHeight: 14px
    letterSpacing: 0em
  tabular-numeric-lg:
    fontFamily: JetBrains Mono
    fontSize: 16px
    fontWeight: '500'
    lineHeight: 20px
    letterSpacing: -0.02em
  tabular-numeric-md:
    fontFamily: JetBrains Mono
    fontSize: 12px
    fontWeight: '500'
    lineHeight: 16px
    letterSpacing: -0.01em
  tabular-numeric-sm:
    fontFamily: JetBrains Mono
    fontSize: 10px
    fontWeight: '500'
    lineHeight: 12px
    letterSpacing: 0em
  label-md:
    fontFamily: Inter
    fontSize: 11px
    fontWeight: '600'
    lineHeight: 14px
    letterSpacing: 0.04em
  label-sm:
    fontFamily: JetBrains Mono
    fontSize: 9px
    fontWeight: '600'
    lineHeight: 12px
    letterSpacing: 0.06em
rounded:
  sm: 0.125rem
  DEFAULT: 0.25rem
  md: 0.375rem
  lg: 0.5rem
  xl: 0.75rem
  full: 9999px
spacing:
  gutter: 0.5rem
  gutter-md: 0.75rem
  gutter-lg: 1rem
  margin: 0.5rem
  margin-md: 0.75rem
  margin-lg: 1rem
  space-2xs: 0.125rem
  space-xs: 0.25rem
  space-sm: 0.375rem
  space-md: 0.5rem
  space-lg: 0.75rem
  space-xl: 1rem
  space-2xl: 1.5rem
---

## Brand & Style

This design system establishes an ultra-high-density analytical workspace built for institutional traders, quantitative researchers, and financial analysts. It combines the rigorous information architecture of legacy trading hardware with modern, high-precision Swiss minimalism and terminal aesthetics.

### Aesthetic Principles
- **Utilitarian Discipline:** Every pixel, border, and character serves data comprehension. Decorative chrome is eliminated in favor of strict, structural delineations.
- **Terminal Clarity:** Contrast is calibrated specifically for multi-monitor workstations and extended operational hours without eye strain.
- **Monetary Precision:** Monospaced figures provide instant visual scanning, absolute spatial stability during real-time data streaming, and zero horizontal jitter.
- **Surgical Feedback:** Micro-interactions, glowing neon states, and high-frequency color coding indicate immediate market momentum without cluttering critical density.

## Colors

The palette is engineered for a dark workspace with high contrast ratios for fast readability across dynamic financial charts, order books, and data grids.

### Surface Architecture
- **Base Canvas (`#0d1117`):** The foundational substrate for workspace viewports and outer margins.
- **Panel Surface (`#161b22`):** Primary background for analytical cards, ticker tables, and inspection panes.
- **Elevated Canvas (`#21262d`):** Interactive inputs, contextual drawers, and modal backdrops.
- **Structural Border (`#30363d`):** 1px structural partitions defining split panes, grid cells, and toolbars.
- **Subtle Rule (`#21262d`):** Secondary dividers and inactive cell borders.

### Functional Neon Accents
- **Market Gain / Primary Accent (`#10b981`):** Represents positive price movement, positive delta, and confirmed buy signals.
- **Market Drop / Risk Accent (`#f43f5e`):** Represents negative return, downward delta, and sell-side activity.
- **Metric Active / Terminal Focus (`#38bdf8`):** Denotes active instrument selection, focus rings, and primary interactive filters.
- **Liquidity Warning / Staged Alert (`#f59e0b`):** Flags halts, wide spreads, high volatility warnings, and pending executions.

### Data Monochromes
- **Primary Text (`#f0f6fc`):** Default for tickers, critical monetary values, and active labels.
- **Secondary Text (`#8b949e`):** Metadata, table header descriptions, and contextual units.
- **Muted Text (`#484f58`):** Disabled states, gridlines, and baseline reference markers.

## Typography

Typography enforces a strict hierarchy: `Inter` manages navigation, view headers, and system labels, while `JetBrains Mono` governs all data points, analytical readouts, code snippets, and financial metrics.

### Typographic Directives
- **Tabular Alignment:** All numerals rendered via `JetBrains Mono` leverage tabular figures by default. Decimal points across columnar data rows must stack precisely along the vertical axis.
- **Header Structure:** Header labels use uppercase tracking (`label-sm` and `label-md`) to clearly distinguish column descriptors from dynamic values.
- **Dynamic Color Coupling:** Numerical changes are paired directly with font weight adjustments (`500` or `700`) during tick flashes to maintain clear readability under rapid redraw cycles.

## Layout & Spacing

The layout model emphasizes high information density and multi-window utility. Space is conserved to maximize visible screen real estate for complex charts, order book ladders, and screener results.

### Grid & Density Rules
- **Modular Tile Engine:** Content arranges on a responsive flex-split and 24-column nested subgrid, using a baseline 4px step interval (`0.25rem`).
- **Zero-Waste Padding:** Panel margins are locked to `0.5rem` to `1rem`. Interior component padding stays between `0.25rem` (`space-xs`) and `0.5rem` (`space-md`).
- **Responsive Adaptations:**
  - **Desktop / Multi-Monitor (≥1440px):** 24-column dense layout with docked toolbars, resizable panes, and simultaneous multi-panel viewports.
  - **Laptop (1024px – 1439px):** Split-view layouts with collapsible inspectors and condensed sidebars.
  - **Compact / Mobile (<1024px):** Single-column stacked cards with swipeable navigation rails, sticky symbol ribbons, and prioritized scalar metrics.

## Elevation & Depth

Depth is established primarily through tonal background shifts and fine structural borders, rather than dramatic dropped shadows. This maintains crisp lines and keeps data legible across multi-window setups.

### Elevation Hierarchy
- **Level 0 (Base Substrate):** `#0d1117` with no shadow. Houses outer canvases and non-interactive structural margins.
- **Level 1 (Docked Tiles & Workspaces):** `#161b22` bounded by a 1px solid `#30363d` outline. No exterior drop shadows.
- **Level 2 (Active Focus & Drag Overlays):** `#21262d` bounded by a 1px solid `#38bdf8` outline with a subtle neon bleed: `box-shadow: 0 0 12px rgba(56, 189, 248, 0.15)`.
- **Level 3 (Floating Tooltips & Popovers):** Translucent backdrop blur (`backdrop-filter: blur(8px)`) using `rgba(22, 27, 34, 0.88)` bounded by a 1px solid `rgba(48, 54, 61, 0.8)`. Minimal atmospheric falloff: `box-shadow: 0 4px 16px rgba(0, 0, 0, 0.45)`.

## Shapes

To preserve screen real estate and maintain a disciplined, terminal-like appearance, corner radii are kept minimal throughout the interface.

### Radius Assignments
- **Micro Radii (`rounded-sm` / 2px):** Applied to badges, table cell tags, sparkline indicators, and micro-metric toggles.
- **Component Base (`rounded` / 4px):** Standard for buttons, input fields, dropdown trigger buttons, tab items, and pill selectors.
- **Container Radii (`rounded-md` / 6px):** Outer boundaries for detachable cards, floating popovers, charts, and modal frames.
- **Circular (`rounded-full`):** Reserved exclusively for live network connection status dots and streaming status pings.

## Components

### Buttons
- **Primary Action:** Solid `#10b981` background with `#0d1117` typography (`JetBrains Mono`, `fontWeight: 600`), 4px border radius, and `0.375rem 0.75rem` padding. Hover introduces a subtle glow (`box-shadow: 0 0 8px rgba(16, 185, 129, 0.4)`).
- **Secondary / Command:** `#161b22` background with a 1px solid `#30363d` outline and `#f0f6fc` text. Hover shifts the border to `#8b949e`.
- **Destructive / Sell:** `#f43f5e` fill or border accent with high-contrast text for high-risk trading operations.

### Data Tables
- **Header:** Sticky positioning, `#0d1117` background, 24px height, uppercase `label-sm` typography with `#8b949e` coloring, and a bottom border of 1px solid `#30363d`.
- **Row Architecture:** 24px or 28px fixed heights. Alternating row zebra tints are avoided; structural delineation relies on 1px subtle rules (`#21262d`). Hover triggers a 1-pixel highlight: background shifts to `#21262d`.
- **Tick Flashing:** Values flashing upward transition from `rgba(16, 185, 129, 0.2)` to transparent over 600ms; downward values transition from `rgba(244, 63, 94, 0.2)` over 600ms.

### Badges & Pill Indicators
- **Positive Metric Badge:** Background `rgba(16, 185, 129, 0.12)`, 1px border `rgba(16, 185, 129, 0.3)`, text `#10b981`, `label-sm` typography, 2px border radius.
- **Negative Metric Badge:** Background `rgba(244, 63, 94, 0.12)`, 1px border `rgba(244, 63, 94, 0.3)`, text `#f43f5e`, `label-sm` typography, 2px border radius.
- **System Tag:** Background `rgba(56, 189, 248, 0.1)`, 1px border `rgba(56, 189, 248, 0.25)`, text `#38bdf8`.

### Input Fields & Selectors
- **Structure:** `#0d1117` background, 1px solid `#30363d` outline, 28px height, `body-md` typography.
- **Focus State:** 1px solid `#38bdf8` border with a subtle neon focus ring (`box-shadow: 0 0 0 1px #38bdf8`).
- **Inline Numeric Steppers:** Paired with monospace numbers and flat endcap toggle buttons (`+` / `-`).

### Micro-Sparklines
- **Rendering:** SVG paths constrained within table cell dimensions (typically 48px to 64px wide by 16px high).
- **Styling:** 1.25px stroke width. Upward trends render in `#10b981` with an optional gradient area fill (`rgba(16, 185, 129, 0.08)`); downward trends render in `#f43f5e` with a matching faded fill (`rgba(244, 63, 94, 0.08)`).

### Analytical Cards & Panes
- **Framing:** 1px border `#30363d`, `#161b22` background, with an integrated 28px titlebar housing tool buttons, panel minimize controls, and window drag handles.

### Glassmorphism Inspection Tooltips
- **Rendering:** Positioned relative to crosshairs or cursor coordinates.
- **Visuals:** Translucent `#161b22` base (`rgba(22, 27, 34, 0.9)`), background blur of 8px, 1px solid `#30363d`, with data-dense key-value pairs formatted via `JetBrains Mono`.