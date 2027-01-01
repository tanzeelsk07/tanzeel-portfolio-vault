# UX Accessibility Validators

`audit_ux_components(UxAuditRequest)` codifies practical accessibility rules for web apps, transactional flows, and game HUD/menu UIs:

| Check Key | Severity | Rule |
| --- | --- | --- |
| `focus_ring_contrast` | `FAIL` | Focus indicator vs surface must achieve WCAG 2.2 non-text `>= 3.0:1` |
| `focus_outline_width` | `FAIL` | Visible outline thickness must be `>= 2.0px` |
| `keyboard_trap` | `FAIL` | Controls must never trap keyboard/gamepad focus without Escape exit |
| `aria_label` | `FAIL` | Interactive radial/menu nodes require accessible labels |
| `tab_order` | `WARN` | Positive `tabindex > 0` disrupts natural DOM/controller navigation order |
| `touch_target` | `FAIL` | Minimum `44×44 px` (`web`) or `48×48 px` (`mobile`) |
| `typography_base` | `FAIL` | Body font size floor `>= 14px` |
| `typography_leading` | `WARN` | Recommended line-height `>= 1.4` |
| `typography_scale` | `WARN` | Hierarchy ratio `>= 1.125` |
| `fluid_clamp` | `FAIL` | CSS `clamp(min, preferred, max)` syntax validator |
| `photosensitivity_flash` | `FAIL` | WCAG 2.3.1 limit strictly `< 3.0 Hz` |
| `reduced_motion` | `FAIL` | Animations must honor `prefers-reduced-motion` |
| `motion_duration` | `WARN` | UI transitions `> 1200ms` flagged for responsiveness review |
