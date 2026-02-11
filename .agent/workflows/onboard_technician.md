---
description: Technician Onboarding Process
---

# How to Onboard New Technicians

1.  **Generate Invite Code**
    - Log in as an existing Technician or Admin.
    - Go to `/tickets/generate-invite/` (hidden endpoint, or button on dashboard if added).
    - Copy the generated code from the success message.

2.  **Send Invite**
    - Share the code with the new technician.

3.  **Onboarding**
    - The new technician navigates to `/tickets/onboarding/` (or usually just `/onboarding` if main urls configured so).
    - NOTE: Currently mapped under `tickets/` app, so likely `/tickets/onboarding/`. Check `urls.py`.

    - They enter their desired Username, Password, and the Invite Code.
    - Upon success, they are automatically logged in, added to the `Technicians` group, and redirected to the Dashboard.

## Troubleshooting
- If the code is invalid or already used, an error message will appear.
- Ensure the `Technicians` group exists (created automatically on first use).
