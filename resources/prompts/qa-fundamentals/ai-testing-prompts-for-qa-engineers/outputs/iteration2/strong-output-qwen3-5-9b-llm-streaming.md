| ID | Behavior | Setup | Action | Oracle | Priority |
| :--- | :--- | :--- | :--- | :--- | :--- |
| TC01 | Happy Path: Stream completes successfully with deterministic checksum. | URL=`https://qapractices.com/playground/llm-chat/streaming/?seed=42&errorRate=50` | Ask (First Answer) | State=`done` AND Checksum=`0c9c6580` | P1 |
| TC02 | Error Handling: Stream fails mid-generation and exposes error state. | URL=`https://qapractices.com/playground/llm-chat/streaming/?seed=42&errorRate=50` | Ask (Second Answer) | State=`error` AND Checksum is NOT `1a1bd392` (initial failure) | P1 |
| TC03 | Recovery: Retry mechanism resolves previous error with specific checksum. | URL=`https://qapractices.com/playground/llm-chat/streaming/?seed=42&errorRate=50` + Previous State=`error` | Retry | State=`done` AND Checksum=`1a1bd392` | P1 |
| TC04 | Partial State: Stop action halts stream and treats 'stopped' as valid terminal. | URL=`https://qapractices.com/playground/llm-chat/streaming/?seed=42&errorRate=50` + Ask (Third Answer) | Stop | State=`stopped` AND Checksum is NOT `e358fbd6` (partial completion) | P1 |
| TC05 | Regeneration: Re-generating a stopped stream completes with specific checksum. | URL=`https://qapractices.com/playground/llm-chat/streaming/?seed=42&errorRate=50` + Previous State=`stopped` | Regenerate | State=`done` AND Checksum=`e358fbd6` | P1 |
| TC06 | Hung Stream: System exposes hung state instead of passing on partial text. | URL=`https://qapractices.com/playground/llm-chat/streaming/?seed=42&errorRate=50` + Ask (Fourth Answer) | Wait for Timeout | State is NOT `done` AND State is NOT `stopped` (Hung/Hanging state exposed) | P1 |
| TC07 | Progress Tracking: Verify completion progress via character counters during stream. | URL=`https://qapractices.com/playground/llm-chat/streaming/?seed=42&errorRate=50` + Ask (Any Answer) | Observe Stream | `data-char-count` < `data-total-chars` while State=`streaming` | P2 |
| TC08 | Terminal State Exclusion: Verify 'done' state does not occur if checksum mismatch. | URL=`https://qapractices.com/playground/llm-chat/streaming/?seed=42&errorRate=50` + Ask (Second Answer) | Observe Stream | State is NOT `done` despite partial text visible (Error takes precedence) | P2 |

**Verification Step:**
- **Coverage Check**: The suite includes tests for `done` (TC01), `error` (TC02), `retry` (TC03), `stopped` (TC04), `regenerate` (TC05), and `hung-stream` (TC06).
- **Assertion Type Check**: All Oracles rely on machine-readable attributes (`State`, `Checksum`, `data-char-count`) rather than visual text matching.
- **Unverifiable Items**: None. All rows map directly to the deterministic facts provided in the Source Context (specific checksums, state transitions, and URL parameters).
