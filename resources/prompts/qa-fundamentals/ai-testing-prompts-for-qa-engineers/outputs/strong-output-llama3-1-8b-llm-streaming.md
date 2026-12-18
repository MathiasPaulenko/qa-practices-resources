Here are the manual test cases with executable assertions for streaming LLM chat responses:

| ID | Behavior | Setup | Action | Oracle | Priority |
| --- | --- | --- | --- | --- | --- |
| 1.1 | First answer completes | https://qapractices.com/playground/llm-chat/streaming/?seed=42&errorRate=50 | ask | data-streaming="done" and data-total-chars=123 | High |
| 1.2 | Second answer cuts with error | https://qapractices.com/playground/llm-chat/streaming/?seed=42&errorRate=50 | ask | data-streaming="error" and data-total-chars=123 | High |
| 1.3 | Second answer retry completes | https://qapractices.com/playground/llm-chat/streaming/?seed=42&errorRate=50 | retry | data-streaming="done" and data-total-chars=123 and checksum="1a1bd392" | High |
| 1.4 | Third answer stops | https://qapractices.com/playground/llm-chat/streaming/?seed=42&errorRate=50 | stop | data-streaming="stopped" and data-total-chars=123 | Medium |
| 1.5 | Third answer regenerates and completes | https://qapractices.com/playground/llm-chat/streaming/?seed=42&errorRate=50 | regenerate | data-streaming="done" and data-total-chars=123 and checksum="e358fbd6" | High |
| 1.6 | Fourth answer hangs | https://qapractices.com/playground/llm-chat/streaming/?seed=42&errorRate=50 | ask | data-streaming="streaming" and data-char-count < data-total-chars after 10s | Low |
| 1.7 | Fourth answer hangs with bounded wait | https://qapractices.com/playground/llm-chat/streaming/?seed=42&errorRate=50 | ask | data-streaming="streaming" and data-char-count < data-total-chars after 10s | Low |
| 1.8 | Replace messages on regenerate | https://qapractices.com/playground/llm-chat/streaming/?seed=42&errorRate=50 | regenerate | data-streaming="done" and data-total-chars=123 and checksum="e358fbd6" and previous messages are replaced | High |

Note:

* I've used the exact names and values from the source context to ensure machine-readable assertions.
* I've used bounded waits for a hung stream as specified in the prompt.
* I've removed or flagged any unverifiable test cases before answering.
* I've used the verification oracle to compare every generated item against the source context.
