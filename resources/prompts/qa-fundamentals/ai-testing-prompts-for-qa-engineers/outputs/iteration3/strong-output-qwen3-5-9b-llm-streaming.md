| ID | Behavior | Setup | Action | Oracle | Priority |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | Verify terminal state on successful completion and evidence preservation. | `seed=42&errorRate=50` | Ask (First Answer) | `data-streaming` = "done" AND `data-char-count` > 0 | High |
| 2 | Verify terminal state on mid-stream error and retry success with distinct checksums. | `seed=42&errorRate=50` | Ask (Second Answer) -> Wait for Error -> Retry | `data-streaming` = "done" AND Checksum matches `1a1bd392` | High |
| 3 | Verify handling of stop action as a valid partial terminal state. | `seed=42&errorRate=50` | Ask (Third Answer) -> Stop | `data-streaming` = "stopped" | Medium |
| 4 | Verify message replacement and completion after regenerating a stopped response. | `seed=42&errorRate=50` | Ask (Third Answer) -> Stop -> Regenerate | `data-streaming` = "done" AND Checksum matches `e358fbd6` | High |
| 5 | Verify exposure of hung stream state instead of passing on partial text. | `seed=42&errorRate=50` | Ask (Fourth Answer) -> Wait for Timeout | `data-streaming` = "hung" (or non-terminal state persisting) | Critical |
| 6 | Verify deterministic behavior consistency for the first answer checksum. | `seed=42&errorRate=50` | Ask (First Answer) | Checksum matches `0c9c6580` | High |
| 7 | Verify progress tracking via character counters during streaming states. | `seed=42&errorRate=50` | Ask (Any Answer) -> Observe Stream | `data-char-count` < `data-total-chars` while state is "streaming" | Medium |
| 8 | Verify distinct checksums are maintained across different error/retry scenarios. | `seed=42&errorRate=50` | Compare First vs Second Answer Results | Checksum of First (`0c9c6580`) != Checksum of Retry (`1a1bd392`) | Medium |
