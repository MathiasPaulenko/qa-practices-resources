Here is a comprehensive set of test cases for an LLM Chat Streaming UI, categorized by functional areas. These cover the core streaming mechanism, error handling, user interaction, and edge cases.

### 1. Core Streaming Functionality
These tests verify the fundamental behavior of text appearing character-by-character or token-by-token.

| ID | Test Case Name | Pre-conditions | Steps | Expected Result |
| :--- | :--- | :--- | :--- | :--- |
| **TC-01** | **Basic Streaming Start & Stop** | User is on the chat page; input field is empty. | 1. Type a prompt.<br>2. Click "Send".<br>3. Observe the response area. | The model starts generating immediately. Text appears incrementally (streaming). Once generation finishes, the cursor stops moving and the text is static. |
| **TC-02** | **Streaming with Long Response** | Same as TC-01. | 1. Send a prompt known to generate a long response (e.g., "Write a poem about...").<br>2. Monitor scroll behavior. | The UI scrolls automatically to keep the latest text visible. The stream continues until completion without freezing or crashing. |
| **TC-03** | **Streaming with Short Response** | Same as TC-01. | 1. Send a simple question (e.g., "What is 2+2?").<br>2. Observe the UI. | The text streams quickly and completes almost instantly. No visual stuttering or layout shift occurs after completion. |
| **TC-04** | **Streaming with Code Blocks** | Same as TC-01. | 1. Send a prompt requesting code (e.g., "Write a Python function...").<br>2. Observe the rendering. | Syntax highlighting updates correctly as tokens arrive. Backticks (`) and language tags are rendered properly before the content inside them. |
| **TC-05** | **Streaming with Markdown Formatting** | Same as TC-01. | 1. Send a prompt requesting a list or bold text.<br>2. Observe rendering. | Bold, italics, headers, and lists render correctly as the stream progresses. The final rendered state matches the static version of the same text. |

### 2. User Interaction & Editing
These tests focus on what happens when the user interacts with the UI *while* the model is streaming.

| ID | Test Case Name | Pre-conditions | Steps | Expected Result |
| :--- | :--- | :--- | :--- | :--- |
| **TC-06** | **Stop Generation Mid-Stream** | Model is actively streaming a response. | 1. Click the "Stop" / "Regenerate" button.<br>2. Observe the stream. | The current token stream halts immediately. No new text appears after the stop action. The partial text remains visible. |
| **TC-07** | **Edit Prompt While Streaming** | Model is actively streaming a response. | 1. Click the input field.<br>2. Type new text or delete existing text.<br>3. Observe the stream. | The current stream pauses or stops gracefully. The UI should not crash or lose focus. (Note: Some designs choose to ignore edits until completion; verify specific product requirement). |
| **TC-08** | **Send New Message While Streaming** | Model is actively streaming a response. | 1. Type a new message in the input box.<br>2. Press Enter or click Send.<br>3. Observe both threads. | The previous stream stops. A new request is queued or sent immediately. The UI handles the state switch cleanly (e.g., showing "Thinking..." or loading spinner). |
| **TC-09** | **Copy Partial Text** | Model is actively streaming. | 1. Select text that has already appeared.<br>2. Right-click and select "Copy".<br>3. Paste into a text editor. | The copied text matches exactly what is displayed on the screen, including any markdown formatting converted to plain text if applicable. |

### 3. Error Handling & Edge Cases
These tests ensure the UI degrades gracefully when things go wrong during streaming.

| ID | Test Case Name | Pre-conditions | Steps | Expected Result |
| :--- | :--- | :--- | :--- | :--- |
| **TC-10** | **Server Timeout During Stream** | Model is actively streaming a long response. | 1. Simulate network latency or server timeout.<br>2. Observe the stream. | The stream stops abruptly. An error message (e.g., "Connection lost" or "Timeout") appears below the partial text. A "Retry" option is provided. |
| **TC-11** | **Model Returns Empty String** | Model is actively streaming. | 1. Trigger a scenario where the model returns an empty response immediately.<br>2. Observe the UI. | The stream completes instantly with no text. The UI shows the message as "empty" or handles it gracefully without showing a broken loading state. |
| **TC-12** | **Model Returns Only Error Message** | Model is actively streaming. | 1. Trigger an internal model error.<br>2. Observe the stream. | The stream stops. The UI displays a user-friendly error message (e.g., "We encountered an issue generating this response") instead of raw stack traces or empty text. |
| **TC-13** | **Network Disconnection During Stream** | Model is actively streaming. | 1. Disconnect internet connection.<br>2. Observe the stream. | The stream stops. A toast notification or banner appears indicating "Offline" or "Connection lost." Reconnecting should allow retrying the last action. |
| **TC-14** | **Rate Limit Exceeded** | Model is actively streaming. | 1. Simulate hitting an API rate limit.<br>2. Observe the stream. | The stream stops. A specific error message regarding "Rate Limit" or "Quota Exceeded" is displayed with instructions on how to proceed (e.g., wait or upgrade). |

### 4. Visual & Accessibility
These tests ensure the UI looks correct and is accessible during the streaming process.

| ID | Test Case Name | Pre-conditions | Steps | Expected Result |
| :--- | :--- | :--- | :--- | :--- |
| **TC-15** | **Cursor Blinking During Stream** | Model is actively streaming. | 1. Observe the end of the text stream.<br>2. Check cursor behavior. | A blinking cursor appears at the very end of the streamed text to indicate the message is still active/generating. It disappears upon completion or error. |
| **TC-16** | **Scroll Lock Behavior** | Model is actively streaming a long response. | 1. Scroll up manually.<br>2. Let the stream continue.<br>3. Observe scroll position. | The UI automatically scrolls down to keep the newest text visible. It should not jump back to the top unless explicitly requested by the user. |
| **TC-17** | **Screen Reader Announcements** | Model is actively streaming. | 1. Enable Screen Reader (NVDA/JAWS/VoiceOver).<br>2. Send a prompt.<br>3. Listen to announcements.
