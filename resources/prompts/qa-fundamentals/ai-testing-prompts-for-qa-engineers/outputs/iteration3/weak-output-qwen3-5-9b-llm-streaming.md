Here is a comprehensive set of test cases for an LLM Chat Streaming UI, categorized by functional areas. These cover the core streaming mechanism, error handling, user interaction, and edge cases.

### 1. Core Streaming Functionality
These tests verify the fundamental behavior of text appearing token-by-token.

| ID | Test Case Name | Pre-conditions | Steps | Expected Result |
| :--- | :--- | :--- | :--- | : |
| **TC-01** | **Basic Text Streaming** | User is on the chat screen; API is connected. | 1. Enter a prompt.<br>2. Click "Send".<br>3. Observe the response area. | Text appears character-by-character (or token-by-token) in real-time without blocking the UI. The final message matches the full API response. |
| **TC-02** | **Streaming Interruption (Stop Generation)** | Streaming is active. | 1. Click "Stop" or "Regenerate" button while text is streaming.<br>2. Observe the stream. | The current stream stops immediately. No new tokens are appended after the stop signal. The partial text remains visible. |
| **TC-03** | **Streaming Resumption** | Stream was stopped mid-generation (TC-02). | 1. Click "Regenerate" or retry.<br>2. Observe the stream. | A new stream starts from scratch (or continues if the backend supports resume, though usually it restarts). The previous partial text is either cleared or preserved depending on design spec. |
| **TC-04** | **Empty Response Handling** | User sends a prompt. | 1. Send a prompt that results in an empty string from the API.<br>2. Observe the UI. | The UI displays a message indicating "No response generated" or shows an empty bubble, rather than freezing or crashing. |
| **TC-05** | **Streaming Speed Variance** | Network latency varies. | 1. Simulate high latency (slow network).<br>2. Send a prompt.<br>3. Observe the stream. | The UI handles slow token arrival gracefully. It does not freeze; it simply waits for the next chunk. The cursor or typing indicator updates appropriately. |

### 2. Error Handling & Recovery
These tests ensure the UI degrades gracefully when the backend fails or times out.

| ID | Test Case Name | Pre-conditions | Steps | Expected Result |
| :--- | :--- | :--- | :--- | :--- |
| **TC-06** | **Network Timeout During Stream** | Streaming is active. | 1. Simulate network disconnection.<br>2. Wait for the timeout threshold. | The stream stops. An error toast or inline message appears ("Connection lost"). A "Retry" button becomes available. Existing text remains visible. |
| **TC-07** | **Server Error (500/503)** | API returns a server error code. | 1. Send a prompt that triggers a backend crash.<br>2. Observe the UI. | The stream halts. A clear error message is displayed (e.g., "Something went wrong"). The user can retry. No infinite loading spinner remains indefinitely. |
| **TC-08** | **Rate Limiting (429)** | API returns a rate limit error. | 1. Send multiple rapid prompts.<br>2. Trigger a 429 response mid-stream. | The stream stops. A specific message ("Rate limit exceeded") is shown. The UI disables the send button temporarily or shows a cooldown timer. |
| **TC-09** | **Incomplete Stream Chunk** | Backend sends partial JSON/Text then closes connection abruptly. | 1. Simulate abrupt socket closure.<br>2. Observe the final state. | The UI renders whatever text was received before the cut-off. It does not crash. An error indicator appears if the message is marked as incomplete by the backend. |

### 3. User Interaction & State Management
These tests focus on how the UI behaves when users interact with it while a stream is active or after completion.

| ID | Test Case Name | Pre-conditions | Steps | Expected Result |
| :--- | :--- | :--- | :--- | :--- |
| **TC-10** | **Typing While Streaming** | Stream is active. | 1. Start a stream.<br>2. Type in the input box while the model is generating text.<br>3. Press Enter. | The new prompt is ignored or queued until the current stream finishes (or handled via specific "interrupt and replace" logic defined in requirements). The UI should not overwrite the streaming text with the new input immediately. |
| **TC-11** | **Copy to Clipboard** | Stream has finished. | 1. Wait for the stream to complete.<br>2. Click the "Copy" icon on the message bubble. | The full text of the generated response (including any code blocks) is copied to the clipboard. A "Copied!" tooltip appears briefly. |
| **TC-12** | **Regenerate Previous Message** | A previous message exists in history. | 1. Click the "Regenerate" icon on a past message.<br>2. Observe the new stream. | The old response is replaced by a new streaming response. The conversation history updates correctly to reflect the new content. |
| **TC-13** | **Scroll Behavior During Stream** | Long response is being generated. | 1. Scroll up to view previous messages.<br>2. Continue scrolling while the stream is active.<br>3. Observe the scroll position. | The UI automatically scrolls down to keep the latest streaming text visible (or maintains a "read more" indicator). Scrolling should not cause the stream to pause or glitch. |
| **TC-14** | **Edit Message Before Completion** | Stream is active. | 1. Click "Edit" on the current message bubble.<br>2. Modify the text.<br>3. Save. | The edit action cancels the streaming process. The input box updates with the new text. The stream stops, and the UI reflects the cancellation state. |

### 4. Edge Cases & Performance
These tests cover unusual inputs and performance constraints.

| ID | Test Case Name | Pre-conditions | Steps | Expected Result |
| :--- | :--- | :--- | :--- | :--- |
| **TC-15** | **Very Long Prompt** | Input box allows long text. | 1. Enter a prompt exceeding the token limit (if applicable) or very large length.<br>2. Send. | The UI handles the submission. If the backend rejects it, an appropriate error is shown. If accepted, streaming begins normally. No memory leaks occur in the DOM. |
| **TC-16** | **Special Characters & Markdown** | API returns text with code blocks, bolding, lists. | 1. Send a prompt expecting code output.<br>2. Observe rendering. | The UI correctly renders Markdown (code blocks, links, bold). The streaming cursor does not break inside a code block or special character sequence. |
| **TC-17** | **Concurrent Streams** | User sends two prompts rapidly. | 1. Send Prompt A.<br>2. Immediately send Prompt B before A finishes.<br>3. Ob
