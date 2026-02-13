---
description: Technician Onboarding Process
---

# How to Onboard New Technicians

This guide outlines the process for adding new IT Support Technicians to the CampusNode system.

## 1. Prerequisites (First-Time Setup)

If no technicians or supervisors exist yet, you must first create a Supervisor account via the command line:

```bash
python manage.py create_supervisor
```
Follow the prompts to create the initial admin account.

## 2. Generate Invite Code

1.  **Log in** as an existing Supervisor or Technician.
2.  Navigate to the Invite Generation page:
    *   **URL**: `/tickets/generate-invite/`
    *   *Note: This page is restricted to authenticated staff.*
3.  Click the **"Generate Invite Code"** button (or submit the form).
4.  **Copy the unique code** presented on the success screen.
    *   *Example format: `8f4b2c1d-9e3a-...`*

## 3. Onboard the New Technician

1.  Send the **Invite Code** to the new staff member.
2.  The new technician must visit the Onboarding page:
    *   **URL**: `/tickets/onboarding/`
3.  They will be prompted to enter:
    *   **Username**
    *   **Password**
    *   **Invite Code**
4.  Upon successful submission:
    *   Their account is created.
    *   They are automatically added to the `Technicians` group.
    *   They are logged in and redirected to the **Technician Dashboard** (`/tickets/dashboard/`).

## 4. Troubleshooting

*   **Invalid Code**: Ensure the code hasn't been used yet. Invite codes are one-time use only.
*   **Permission Errors**: If the new user cannot access the dashboard, verify they were correctly added to the `Technicians` group in the Django Admin panel (`/admin/`).
*   **Login Issues**: Ensure the user is not trying to log in via the standard student login page if they haven't been onboarded yet.
