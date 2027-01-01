# W3C DTCG Parser & Multi-Target Exporters

## Input Support

`parse_dtcg(doc)` supports:

- Nested W3C DTCG objects using `$value` and `$type` metadata keys.
- Flat `{ "token-name": "#rrggbb" }` dictionaries for simple CI configs.
- `{group.subgroup.token}` alias references with recursive resolution and cycle detection (`DtcgParseError`).
- Explicit errors for unresolved aliases, non-string `$value` entries, and non-object roots.

## Supported Output Formats

| Format Key | Target | Notes |
| --- | --- | --- |
| `css` | CSS Custom Properties | Emits `light-dark(light, dark)` when `dark_tokens` is provided |
| `scss` | Sass Variables | `$color-<token>: #rrggbb;` |
| `tailwind` | Tailwind CSS v4 | `@theme { --color-<token>: ... }` |
| `tailwind_json` | Tailwind v3 JSON | `{ "theme": { "extend": { "colors": ... } } }` |
| `w3c` | W3C DTCG JSON | Normalized `$value` / `$type: "color"` map |
| `figma` | Figma Variables | Mode-keyed variable collection (`default` / `dark`) |
| `unreal_json` | Unreal Engine Slate/UMG | Exact linear-light `LinearColor` RGBA floats alongside sRGB hex |
| `unreal_ini` | Unreal Engine Config INI | `[/Script/SlateCore.DesignTokenTheme]` array rows |
| `android_xml` | Android Resources | `<resources><color name="...">...</color></resources>` |
