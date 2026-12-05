# Shell motion helpers

The pure QtQuick motion primitives in `components/motion/` are:

- `HoverLift`, `PressSquish`, `SlideIn`, `ScaleIn` and `CrossFade`: wrappers
  that transform or fade caller-supplied content.
- `Stagger`: schedules a reveal by index and step duration.
- `ChamferReveal`: masks caller content with an angled animated reveal when shaders
  are enabled, and shows or hides it immediately in reduced-motion/low quality.
- `NumberRoll`, `RingSweep`, `SpectrumSmoothing` and `ShimmerLoading`: animate
  numeric displays, an assigned ring value, spectrum samples and a loading sheen.

They use the shared Theme durations and reduce or disable animation when
`reduceMotion` is enabled or quality is low. The mask rendering and pointer behavior are untested. Static qmllint passes in this sandbox; offscreen and live session
behavior remains UNTESTED-LIVE because the native Qt runtime libraries are absent.

The Theme quality policy retains the chosen level while game mode or low battery
temporarily selects low, restoring the preference when both clear. Blur, shadow,
shader, spectrum-rate and animation-scale recommendations are exposed as tokens.
Battery and game-mode inputs are wired to event-driven adapters but have not been
verified in a live session. These settings are not evidence of measured
performance. UNTESTED-LIVE.

Theme colour tokens have 300 ms Qt colour interpolation; low quality,
reduce-motion and explicit immediate requests set the duration to zero. Pack
transition effects and this interpolation are UNTESTED-LIVE.

Staggered reveals reschedule when their index, delay or animation policy changes;
turning on reduced motion during a pending reveal makes it visible immediately.
Motion helpers use the theme easing for their visual transitions. Rendering and
runtime policy changes remain UNTESTED-LIVE.

`Surface` applies a theme-coloured decorative shadow only when the quality
policy enables shadows. Compositor background blur is not implemented by this
pure-QML effect. The shadow appearance and cost are UNTESTED-LIVE.

`services/SurfaceEntrance.qml` is a pure QtQuick wrapper used when a lazy
surface is created. It selects fade, scale, slide or no entrance from the
validated per-surface motion tokens, applies the configured duration and easing,
and resolves immediately for low quality or reduced motion. Windows are still
unloaded immediately when hidden, so it does not provide an exit animation.
Compositor geometry and actual transition rendering remain UNTESTED-LIVE.
