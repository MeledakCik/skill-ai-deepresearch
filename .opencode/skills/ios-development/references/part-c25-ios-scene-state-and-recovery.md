## C25. iOS scene state and recovery

Map each value to its owner and lifetime. Separate shared account state, per-window navigation, transient control state and saved drafts. Pick observation APIs supported by the deployment target. Give collections stable IDs. Route a deep link through authentication and validate its record before showing a detail.

Tie asynchronous work to selection and cancel when it changes. Discard late completions by request identity. Apply UI changes on the main actor. Keep expensive work away from rendering. Persist drafts before discarding the view and reopen by durable ID after relaunch.

Exercise offline edits, denial of optional access, background and return, large type, VoiceOver focus and a second window where supported. Example: select A then B. Resolve B first and A last. Only B may populate the active detail. Verify a denied permission leaves a manual path. Record target, OS, build, simulator and hardware-only gaps.

[SwiftUI model data](https://developer.apple.com/documentation/swiftui/managing-model-data-in-your-app) · [XCUIApplication](https://developer.apple.com/documentation/xctest/xcuiapplication)
