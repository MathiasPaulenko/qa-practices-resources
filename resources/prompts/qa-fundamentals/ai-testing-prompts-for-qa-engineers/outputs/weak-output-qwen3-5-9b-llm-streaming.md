Here is a comprehensive set of test cases for an LLM Chat Streaming UI, categorized by functional areas. These cover the core streaming mechanism, error handling, user interaction, and edge cases.

### 1. Core Streaming Functionality
These tests verify the fundamental behavior of text appearing character-by-character or token-by-token.

| ID | Test Case Name | Pre-conditions | Steps | Expected Result |
| :--- | :--- | :--- | :--- | :--- |
| **TC-01** | **Basic Streaming Start & Stop** | User is on the chat page; input field is empty. | 1. Enter a prompt.<br>2. Click "Send".<br>3. Observe the response area. | Text appears incrementally (streaming) until completion. The cursor moves to the end of the generated text. |
| **TC-02** | **Streaming with Long Response** | System is ready. | 1. Send a prompt known to generate a long response (e.g., "Write a poem about...").<br>2. Monitor performance. | The UI handles the continuous stream without freezing or lagging. Text renders smoothly even for thousands of tokens. |
| **TC-03** | **Streaming with Short Response** | System is ready. | 1. Send a simple question (e.g., "What is 2+2?").<br>2. Observe the response. | The short text streams quickly and completes almost instantly without visual glitches. |
| **TC-04** | **Streaming with Code Blocks** | System is ready. | 1. Send a prompt requesting code (e.g., "Write a Python script to scrape a website").<br>2. Observe the output. | Code blocks are rendered correctly as they stream. Syntax highlighting updates dynamically if supported, or plain text appears cleanly without breaking markdown formatting. |
| **TC-05** | **Streaming with Markdown Formatting** | System is ready. | 1. Send a prompt requesting a list and bold text.<br>2. Observe the output. | Headers, lists, bold/italic text, and links appear correctly as they are streamed. No "half-rendered" markdown artifacts (e.g., `**` appearing without closing). |
| **TC-06** | **Streaming with Images/Media** | System is ready; backend supports image generation. | 1. Send a prompt requesting an image.<br>2. Observe the response area. | Text explanation streams first. Once the image URL is ready, the placeholder updates to the actual image. No layout shift occurs when the image loads. |

### 2. User Interaction & Interruption
These tests focus on how the UI behaves when the user interacts with a streaming response.

| ID | Test Case Name | Pre-conditions | Steps | Expected Result |
| :--- | :--- | :--- | :--- | :--- |
| **TC-07** | **Stop Generation (Abort)** | Streaming is in progress. | 1. Click the "Stop" or "Regenerate" button.<br>2. Observe the stream. | The streaming immediately halts. No new tokens are fetched. The partial text remains visible. |
| **TC-08** | **Edit Prompt During Streaming** | Streaming is in progress. | 1. Click on the input field while the model is typing.<br>2. Type a few characters.<br>3. Observe focus state. | Focus shifts to the input field gracefully. The streaming pauses or continues depending on app logic (usually pauses). No text corruption occurs. |
| **TC-09** | **Regenerate Previous Message** | A previous message has been fully generated. | 1. Click "Regenerate" on a specific message.<br>2. Observe the new stream. | The old response is cleared or hidden, and a new stream begins for that specific turn. |
| **TC-10** | **Copy to Clipboard During Stream** | Streaming is in progress. | 1. Select text while it is streaming.<br>2. Click "Copy".<br>3. Paste into another app. | The copied content matches exactly what is currently visible on the screen (not including future tokens that haven't arrived yet). |
| **TC-11** | **Scrolling During Long Stream** | Response is very long. | 1. Scroll down to see older messages.<br>2. Continue streaming a new response at the top. | The viewport scrolls automatically to keep the latest streamed text visible (optional feature) or remains static without cutting off the view. |

### 3. Error Handling & Edge Cases
These tests ensure the UI degrades gracefully when things go wrong.

| ID | Test Case Name | Pre-conditions | Steps | Expected Result |
| :--- | :--- | :--- | :--- | :--- |
| **TC-12** | **Network Timeout During Stream** | Network is unstable or slow. | 1. Send a prompt.<br>2. Simulate network latency drop mid-stream.<br>3. Wait for timeout. | The stream stops. An error message appears (e.g., "Connection lost"). The partial text generated so far remains visible. A retry option is available. |
| **TC-13** | **Server Error (500/503)** | Backend server is down or overloaded. | 1. Send a prompt.<br>2. Observe the response area. | No streaming occurs. An immediate error toast or banner appears with a retry button. The input field remains usable. |
| **TC-14** | **Empty Response Stream** | Prompt triggers an empty result. | 1. Send a prompt that results in no content.<br>2. Observe the output. | The UI does not hang waiting for text. It either shows "No response" or completes instantly with an empty block, then handles the next input. |
| **TC-15** | **Streaming Truncated by Token Limit** | Model has a strict output limit. | 1. Send a prompt requiring more tokens than the limit.<br>2. Observe the end of the stream. | The stream stops exactly at the token limit. A message like "Response truncated" appears if applicable, or it simply ends cleanly without crashing. |
| **TC-16** | **Invalid Input Handling** | Input field contains only spaces or special chars. | 1. Enter invalid input.<br>2. Click Send. | The system processes the request (streaming starts) or returns a polite error immediately. No infinite loading spinner appears. |

### 4. Performance & Visual Stability
These tests ensure the UI doesn't look broken during high-frequency updates.

| ID | Test Case Name | Pre-conditions | Steps | Expected Result |
| :--- | :--- | :--- | :--- | :--- |
| **TC-17** | **No Layout Shift (CLS)** | Page is loaded. | 1. Send a prompt.<br>2. Observe the DOM elements during streaming. | The position of previous messages and the input bar does not jump or shift as new text characters are appended. |
| **TC-18** | **Memory Leak Check** | Run multiple rapid streams. | 1. Rapidly send prompts (e.g., 50 times in a row) without closing the app.<br>2. Monitor browser memory usage. | Memory usage stabil
