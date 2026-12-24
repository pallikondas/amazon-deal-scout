# Amazon.in Deal Scout — Design System

Lightweight brand and UI guidelines extracted from [`index.html`](../index.html). Paired with [`tokens.css`](./tokens.css).

## Visual Direction

- **Tone:** Daylight-warm, crisp, high-trust shopping assistant. Clean hairline borders and generous whitespace instead of heavy shadows or dark neon accents.
- **Responsive:** Mobile-first single-column cards (`sm:` switches deal cards to horizontal thumbnail + details layout). Max content width `max-w-5xl` (`1024px`).

## Color Palette

| Role | Token | Hex | Usage |
| --- | --- | --- | --- |
| Page Canvas | `--color-canvas` | `#F7F6F2` | Body background, subtle chip fills |
| Surface | `--color-surface` | `#FFFFFF` | Cards, header, composer, inactive pills |
| Primary Ink | `--color-ink` | `#151922` | Headings, active pills, primary buttons |
| Muted Ink | `--color-muted` | `#5D6575` | Metadata, helper text, secondary copy |
| Hairline Border | `--color-borderline` | `#E6E4DD` | Dividers, card outlines, input frames |
| Brand Accent | `--color-brand-500` | `#D97706` | Primary deal CTAs, discount badges, highlights |
| Brand Hover | `--color-brand-600` | `#B45309` | Hover state for brand CTAs |
| Brand Tint | `--color-brand-50` | `#FFFBEB` | Soft accent icon containers |
| Trust / Verified | `--color-trust-700` | `#047857` | Verified seller badges, automated snapshot banner |
| Trust Tint | `--color-trust-50` | `#ECFDF5` | Background for trust/status banners |

## Typography

- **Display / Headings / Prices:** `Plus Jakarta Sans`, `Inter`, system sans-serif (`font-display`)
- **Body / Controls / Metadata:** `Inter`, system sans-serif (`font-sans`)
- **Page title (`h1`):** `text-base sm:text-lg font-bold tracking-tight`
- **Deal title (`h3`):** `text-sm sm:text-base font-semibold leading-snug line-clamp-2`
- **Micro labels / badges:** `11px` (`text-[11px]`)

## Components & Rules

- **Deal Cards:** `<article data-deal-category="...">`, `rounded-2xl`, `bg-surface`, `border border-borderline`, hover elevates subtly (`hover:border-ink/25 hover:shadow-md`).
- **Focus Filter Pills:** `rounded-full px-3 py-1 text-xs font-medium`; active pill uses `bg-ink text-white`, inactive uses `bg-surface border border-borderline text-muted`. Always maintain `aria-pressed`.
- **Seller / Data Honesty Badges:**
  - Verified seller (`>90%`): emerald `bg-trust-50 text-trust-700 border border-trust-100`.
  - Unverified / RSS mode: amber `bg-amber-50 text-amber-800 border border-amber-200/80` (*"Verify seller on Amazon"*).
- **CTAs:** Direct product links say **Buy on Amazon.in**; Amazon search URLs (`/s?k=...`) say **Search on Amazon.in**.
- **Thumbnails:** Prefer `object-contain` on white; fall back to category-tinted SVG illustrations (`slate-50`, `amber-50/70`, `emerald-50/70`) when image URLs are unavailable.
- **Avoid:** Purple-on-dark gradients, pulsing biscuit pills above headlines, over-nested cards (3+ levels), and unescaped external HTML.
