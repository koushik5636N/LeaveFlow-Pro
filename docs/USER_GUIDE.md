# LeaveFlow Pro — User Guide
**A Non-Technical Guide to Managing Leave Requests & Approvals**  
**Version:** 1.0.0  

---

## 1. Introduction
Welcome to **LeaveFlow Pro** — your company's smart leave management system. LeaveFlow Pro makes requesting time off transparent, fast, and simple while automatically calculating company policies, weekend sandwich rules, and team capacity.

---

## 2. Understanding Your Dashboard & Personas

### Instant Persona Switcher
At the top right of the screen, you can switch between different demo personas with one click:
- 👩‍💻 **Sarah Chen** (*Senior Engineer*): Regular employee applying for vacations, comp-off, and sick leave.
- 🐣 **Alex Patel** (*Junior Engineer on Probation*): Demonstrates how the system guides employees during their 90-day onboarding period.
- 👔 **David Miller** (*Engineering Manager*): Reviews direct report leave requests, verifies team sprint capacity, and grants Tier 1 approvals.
- 🏛️ **Elena Rostova** (*HR Director*): Handles company-wide multi-tier approvals, policy overrides, and blackout window management.
- 👑 **Marcus Vance** (*VP of Engineering*): Executive authority with emergency override permissions.

---

## 3. How to Apply for Leave (Step-by-Step)

```
+-------------------------------------------------------------+
| 1. Select Category   --> [ 🌴 Paid Annual Leave           ] |
| 2. Pick Dates        --> [ 2026-09-11 ] to [ 2026-09-14 ]   |
| 3. Live Calculation  --> 🥪 Sandwich Applied: 4 Days Total  |
| 4. Enter Reason      --> "Attending annual family wedding"  |
| 5. Click Submit      --> 🚀 Submit into Approval Workflow   |
+-------------------------------------------------------------+
```

### Step 1: Choose Your Leave Category
- **🌴 Paid Annual Leave:** For planned holidays and personal time off.
- **🏥 Sick Leave:** For medical illness. (Note: Leaves longer than 2 days require a doctor's certificate).
- **⏳ Compensatory Off (Comp-Off):** Credits earned for working on weekends or holidays.
- **📋 Unpaid Leave (Loss of Pay):** Used when paid allowances have been fully utilized.

### Step 2: Select Your Dates & Review the Real-Time Calculator
As soon as you choose your start and end dates, LeaveFlow Pro's live simulator calculates:
- **Standard Working Days:** The exact weekdays (Monday to Friday) you are taking off.
- **Sandwich Rule Alert:** If your leave starts on a Friday and ends on a Monday, the system will highlight:  
  *🥪 Sandwich Rule Applied: 2 working days + 2 weekend days = 4 total deducted days.*
- **Department Capacity Check:** Tells you if team attendance is safe or if other teammates are already away.

### Step 3: Enter Your Reason & Submit
Type a brief note explaining your coverage plan (e.g. *"Maya will handle emergency bug fixes"*). Click **🚀 Submit into Multi-Tier Approval Workflow**. Your balance is safely reserved, and your manager is immediately notified.

---

## 4. How Managers Review Requests (Approvals Queue)

1. Switch your persona to **👔 David Miller (Manager)**.
2. Click the **📥 Reviewer Inbox** tab on the right.
3. You will see all pending leave requests from your team:
   - **Employee Name & Dates**
   - **Policy Badges:** (e.g., *Sandwich Rule Applied (+2d)*, *Multi-Tier Escalation Required*).
4. Click **Approve** to grant approval:
   - If the leave is $\le 3$ days, it is **immediately finalized**.
   - If the leave is $> 3$ days or during a Blackout window, the system automatically routes it to **HR Director Elena** for secondary sign-off.
5. Click **Reject** to decline the request with an explanation. The employee's reserved balance is **automatically refunded**.

---

## 5. Cancelling a Request
Need to change your plans?
1. Go to the **📋 My Requests** tab.
2. Find your pending or approved request.
3. Click **Cancel Request**. Your leave status updates to `CANCELLED`, and your leave days are instantly credited back to your balance.

---

## 6. Frequently Asked Questions (FAQ)

**Q: What happens if I fall sick unexpectedly and don't have a doctor's note yet?**  
*A:* Check the **Emergency / Unplanned Notice** box on the application form. LeaveFlow Pro grants an emergency **72-hour grace period**, allowing your application to proceed immediately while you obtain your certificate.

**Q: Why was my leave escalated to HR?**  
*A:* Leaves exceeding 3 working days, leaves during corporate blackout periods (such as quarterly release freezes), or leaves when team capacity drops below 70% automatically require secondary HR approval to ensure fair workload distribution.

**Q: Where can I see a record of approvals and changes?**  
*A:* Click the **🛡️ Audit Trail** tab on the dashboard to view an immutable, chronological history of every submission, approval note, and balance adjustment.
