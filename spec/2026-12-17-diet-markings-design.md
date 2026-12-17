# Diet markings in the feeds — design

Date: 2026-12-17
Status: approved

## Why

Since the original design (2026-08-20) ISS has started filling `div.diets_container`
for Kastelli. Publish those codes in both feeds.

## Source analysis

Verified against the live weeks of 2026-11-30, 2026-12-07 and 2026-12-14:

- Each marking is a `<div class="diet diet_M" title="Maidoton">` that follows the
  `span.menu_item_name` it belongs to.
- Codes seen: `L`, `M`, `G`. The page legend also lists `V` (vegaaninen).
- Main and vegetarian dishes carry codes; side dishes never do. A missing code
  therefore means "not marked", not "contains".

## Approaches

ISS marks a whole dish (`Nakkikastike, keitetyt perunat`), but Perhe.app splits items
on `, ` and shows the parts on separate lines.

- **Once, after the dish** — shorter, but the app shows `Nakkikastike` unmarked, as if
  only the potatoes were gluten-free. Rejected.
- **On every part** (chosen) — `Nakkikastike (M, G), keitetyt perunat (M, G)`. Longer but
  accurate: the codes all mean "free of", so what holds for the dish holds for each part.

## Design

- **Parser** — `Section.items` holds `Item(name, diets)`; codes keep the source order. A
  marking with no dish of its own is dropped, never attached to the previous dish.
- **Store** — a marked dish is saved as `{"name": ..., "diets": [...]}`, an unmarked one
  as a plain string, as before. Older archive entries load unchanged.
- **Feeds** — RSS and the calendar description use `Dish (M, G)`, the notation Aromi
  itself emits. Commas inside parentheses do not split a dish. The calendar event title
  carries no markings.

## Non-goals

- Translating codes (e.g. `V` to Aromi's `VEGA`).
- Backfilling earlier weeks; each run marks the weeks it scrapes.
