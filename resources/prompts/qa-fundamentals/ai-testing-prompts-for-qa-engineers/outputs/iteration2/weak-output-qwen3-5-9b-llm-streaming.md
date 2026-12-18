Here is a comprehensive set of test cases for an LLM Chat Streaming UI, categorized by functionality, performance, error handling, and accessibility.

### 1. Functional Test Cases (Core Streaming Logic)

| ID | Test Case Name | Pre-conditions | Steps | Expected Result |
| :--- | :--- | :--- | :--- :--- |
| **F01** | **Basic Text Streaming** | User is on the chat page; input field is empty. | 1. Enter a prompt.<br>2. Click "Send".<br>3. Observe the response area. | The model's response appears character-by-character (or token-by-token) in real-time, starting immediately after the first token is received. |
| **F02** | **Markdown Rendering During Stream** | Model supports Markdown. | 1. Send a prompt asking for code or bold text.<br>2. Observe rendering as tokens arrive. | Formatting (bold, italics, code blocks) renders correctly as the stream progresses. The final output matches the static version exactly. |
| **F03** | **Stop Generation Early** | A long response is currently streaming. | 1. Click the "Stop" or "Regenerate" button while text is appearing.<br>2. Observe the UI state. | Streaming halts immediately. The partial text generated so far remains visible. The cursor stops moving. |
| **F04** | **Edit/Replace Previous Message** | A previous response has finished streaming. | 1. Click "Regenerate" or edit the prompt.<br>2. Send new request. | The old message is replaced (or appended, depending on design) by the new stream without duplicating content. |
| **F05** | **Empty Response Handling** | Model returns an empty string or null. | 1. Send a prompt that triggers an empty response.<br>2. Observe the UI. | The UI does not crash. It either displays a placeholder, shows "No response," or remains blank gracefully without infinite loading spinners. |
| **F06** | **System Message Injection** | Model is mid-stream. | 1. Trigger a scenario where the model needs to inject a system warning (e.g., safety filter). | The stream pauses briefly, displays the system message, and then resumes or stops cleanly depending on configuration. |

### 2. Performance & Latency Test Cases

| ID | Test Case Name | Pre-conditions | Steps | Expected Result |
| :--- | :--- | :--- | :--- :--- |
| **P01** | **Time-to-First-Token (TTFT)** | Network is stable. | 1. Send a prompt.<br>2. Measure time from click to first character appearing. | TTFT should be within acceptable limits (e.g., < 500ms for local, < 1s for remote). The UI should not show a full loading spinner before the first token. |
| **P02** | **Streaming Latency Consistency** | Stable network conditions. | 1. Send multiple prompts of varying lengths.<br>2. Measure the delta between tokens. | Tokens should arrive at a consistent rate (e.g., ~30-50 tokens/sec). No long pauses (>2s) unless the model is actually thinking/generating. |
| **P03** | **Network Interruption Recovery** | Network connection drops mid-stream. | 1. Disconnect network while streaming.<br>2. Reconnect network after 5 seconds.<br>3. Observe UI. | The UI should handle the disconnect gracefully (e.g., show "Connection lost"). Upon reconnect, it may retry or display the last received chunk without duplicating text. |
| **P04** | **Large Context Window Handling** | Prompt uses a large context window. | 1. Send a prompt with a massive input history.<br>2. Observe streaming speed. | The UI should not freeze or lag during the initial token generation, even if the backend is processing a heavy load. |

### 3. Error Handling & Edge Cases

| ID | Test Case Name | Pre-conditions | Steps | Expected Result |
| :--- | :--- | :--- | :--- :--- |
| **E01** | **Rate Limiting (429)** | API rate limit is reached. | 1. Send rapid requests until rate limited.<br>2. Observe the stream initiation. | The UI displays a clear error message ("Rate limit exceeded") instead of starting an empty stream or hanging indefinitely. |
| **E02** | **Server Timeout** | Backend takes too long to start generating. | 1. Send a prompt that triggers a timeout.<br>2. Wait for the timeout duration. | The UI shows a timeout error message and offers a "Retry" button. No partial text should be displayed if the stream never started. |
| **E03** | **Invalid JSON/Stream Format** | Backend returns malformed SSE (Server-Sent Events) data. | 1. Mock the backend to return invalid JSON in the stream.<br>2. Observe UI behavior. | The UI catches the parsing error, logs it internally, and displays a user-friendly error message ("Failed to parse response") rather than crashing. |
| **E04** | **Max Token Limit Reached** | Model reaches its output token limit mid-stream. | 1. Send a prompt requiring > max tokens.<br>2. Observe the end of the stream. | The stream stops naturally at the limit. The UI does not show a loading spinner after the last character; it shows the completed text. |

### 4. User Experience (UX) & Accessibility

| ID | Test Case Name | Pre-conditions | Steps | Expected Result |
| :--- | :--- | :--- | :--- :--- |
| **U01** | **Typing Indicator Visibility** | No response has started yet. | 1. Click send.<br>2. Observe the area before the first token. | A subtle "Thinking..." or pulsing indicator appears briefly until the first token arrives, preventing user confusion about whether the request was sent. |
| **U02** | **Scroll Behavior During Stream** | Response is long and scrolling is required. | 1. Scroll up to view previous messages.<br>2. Send a new prompt that generates a long response. | The UI automatically scrolls down to keep the latest streaming text visible. It should not jump erratically. |
| **U03** | **Copy to Clipboard** | Response is fully streamed. | 1. Click the "Copy" icon on the final message.<br>2. Paste into a text editor. | The copied text matches the rendered Markdown exactly (including code blocks). |
| **U04** | **Screen Reader Compatibility** | User has screen reader enabled. | 1. Navigate to the chat stream using keyboard only.<br>2. Listen to announcements as tokens arrive. | The screen reader announces new content appropriately without causing excessive repetition or confusion due to rapid updates. |
| **U05** | **Dark Mode / Theme Switching** | User switches theme mid-stream. | 1. Start a stream in Light mode.<br>2. Switch to Dark mode while streaming.<br>3. Observe text rendering. | The text color and background update instantly to match the new theme without losing focus or breaking layout. |

###
