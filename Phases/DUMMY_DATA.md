# Dummy Company and Seed Data

## Company
- Name: Coderize Technologies Pvt. Ltd.
- Industry: Software Development
- Location: Pune, Maharashtra, India
- Currency: INR
- Timezone: Asia/Kolkata
- Demo dataset only; all people and contact details must be synthetic.

## Organization
Departments:
1. Engineering
2. QA
3. HR
4. Sales
5. Marketing

Suggested employee distribution:
- Engineering: 20
- QA: 8
- HR: 5
- Sales: 7
- Marketing: 10
Total employees: 50.

Add 10 interns across departments. The 50 employees include the 5 managers and 2 HR administrators; do not add those roles on top of the 50.

## Role accounts
Seed:
- 1 Super Admin
- 2 HR Admins
- 5 Managers
- Employee accounts for remaining employees and interns

Use clearly documented demo passwords only in local seed configuration. Hash passwords before storage. Do not reuse these demo credentials in a deployed environment.

## Synthetic employee attributes
Include:
- Employee code
- First and last name
- Work email using a reserved example domain such as `example.test`
- Department and designation
- Manager
- Employment type: permanent, contract, intern
- Employment status
- Joining date
- Salary structure where applicable
- Leave entitlement and current balance
- Attendance history
- Document metadata

Do not use real phone numbers, real email addresses, real addresses, or real identity numbers.

## Dataset variety
Create records that make the application demo useful:
- New joiners and employees with several years of tenure.
- Active, completed, and soon-to-expire internships.
- Pending, approved, rejected, and cancelled leave requests.
- Different leave types and balances.
- Attendance records with present, absent, half-day, and approved leave states.
- Different salary bands by designation, using synthetic INR amounts.
- At least three payroll periods for demo history.
- Draft, approved, and issued document records.
- Appraisal cycles with pending and completed reviews.
- Pending and completed onboarding checklist items.
- Automation runs with success and failure examples.

## Seed process
- Make seeding deterministic and safe to rerun.
- Use a dedicated command, for example `python -m app.database.seed`.
- Avoid creating duplicate records on repeated runs.
- Clearly separate seed data from production migration logic.
