| ID | Behavior | Setup | Action | Oracle | Priority |
| :--- | :--- | :--- | :--- | :--- | :--- |
| TC-01 | Client-side Email Validation | `#pf-email` is empty; focus moves out of field. | Enter invalid email (e.g., "bad@") and blur. | `#pf-email` has `data-field-state="invalid"` | High |
| TC-02 | Dependent Field State Exposure | Country select is populated. | Select a specific country from the dropdown. | `#pf-state` exposes `data-select-state` attribute; `#pf-city` exposes `data-select-state`. | Medium |
| TC-03 | Username Availability Check | Form fields are filled with valid data. | Attempt to submit the form once. | `#pf-username` exposes `data-username-state`; if available, `data-available-username="available_qa_user"`. | High |
| TC-04 | Duplicate Submit Protection | Seed 42 active; first submit initiated (loading state). | Double-click the submit button immediately after the first click. | No duplicate submission occurs; UI ignores second click during loading. | Critical |
| TC-05 | Deterministic Server Failure Handling | Seed 42 with `errorRate=50`; form filled validly. | Click submit twice in rapid succession (simulating failure then success). | First attempt fails; second attempt succeeds without duplicate submission. | Critical |
| TC-06 | Error Summary Accessibility | Form contains invalid data or server error occurred. | Trigger validation errors or wait for server failure response. | `#pf-error-summary` is visible with `data-error-count` attribute set and anchor links focus on invalid fields. | High |
| TC-07 | Client Readiness Verification | Page load complete. | Inspect the registration form container. | `#pf-registration-form` has `data-client-ready="true"`. | Medium |
| TC-08 | Successful Submission State | All validations pass; server responds successfully. | Submit the form with valid data. | `#pf-registration-form` has `data-form-state="success"` and `#pf-success-reference` exposes `data-reference` matching regex `REG-[0-9A-F]{8}`. | High |
