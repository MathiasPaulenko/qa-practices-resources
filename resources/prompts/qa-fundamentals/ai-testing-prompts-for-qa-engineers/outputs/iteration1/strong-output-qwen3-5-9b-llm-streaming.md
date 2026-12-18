| ID | Behavior | Setup | Action | Oracle | Priority |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | Happy path completion (Terminal State: Done) | seed=42, errorRate=0 | Click 'ask' | data-streaming == "done" AND data-total-chars == "0c9c6580" | Critical |
| 2 | Mid-stream error recovery (Terminal State: Error -> Retry Success) | seed=42, errorRate=50 | Click 'ask', wait for error, Click 'retry' | data-streaming == "done" AND data-total-chars == "1a1bd392" | Critical |
| 3 | User interruption (Terminal State: Stopped) | seed=42, errorRate=0 | Click 'ask', while streaming, Click 'stop' | data-streaming == "stopped" AND data-char-count < data-total-chars | High |
| 4 | Regeneration after stop (Terminal State: Done) | seed=42, errorRate=0 | Click 'ask', wait for completion, Click 'regenerate' | data-streaming == "done" AND data-total-chars == "e358fbd6" | High |
| 5 | Hung stream detection (Non-terminal State) | seed=42, errorRate=0 | Click 'ask' (configured to hang) | Wait timeout expires AND data-streaming != "done" AND data-streaming != "error" AND data-streaming != "stopped" | Critical |
| 6 | Error state persistence without retry | seed=42, errorRate=50 | Click 'ask', wait for error | data-streaming == "error" AND data-total-chars == "1a1bd392" (or similar error marker) | High |
| 7 | Partial completion before stop (State Transition) | seed=42, errorRate=0 | Click 'ask', wait until ~50% chars, Click 'stop' | data-streaming == "stopped" AND data-char-count > 0 | Medium |
| 8 | Retry after hung stream recovery (if applicable) | seed=42, errorRate=0 | Click 'ask' (hang), Wait timeout, Click 'retry' | data-streaming == "done" OR data-streaming == "error" (depending on retry logic) | High |
