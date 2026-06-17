# Sale Approval Custom — Odoo 19 Enterprise

## Overview
This module adds a **quotation approval workflow** to the Sales module.  
Before a salesperson can send a quotation to a customer, a designated **Sale Approver** must review and approve it.

---

## Features

| Feature | Description |
|---|---|
| **Send for Approval** button | Appears on quotations in Draft/Sent state. Sends an email to every user in the *Is Sale Approver* group. |
| **Approve / Reject** buttons | Visible **only** to Sale Approvers while an approval request is pending. |
| **`approval_done` boolean** | Automatically set to `True` when an approver clicks *Approve*. |
| **Send (default) button** | Hidden until `approval_done = True`. After approval the standard Odoo *Send by Email* button reappears. |
| **Is Sale Approver group** | New security group visible in Settings. Only users in this group receive approval emails. |
| **Settings toggle** | *Sales → Configuration → Settings* shows the feature toggle and explains how to assign approvers. |
| **Chatter messages** | Every approval action is logged in the quotation's chatter. |
| **Approval info tab** | *Other Info* tab shows request date, approver name, and approval date. |

---

## Installation

1. Copy the `sale_approval_custom` folder into your Odoo addons path.
2. Restart the Odoo server.
3. Go to **Apps**, search for *Sale Approval Custom*, and click **Install**.

---

## Configuration

1. Go to **Settings → Sales → Quotation Approval by Designated Approver** and enable it.
2. Go to **Settings → Users & Companies → Users**.
3. Open the user who should be the approver.
4. Under **Permissions / Technical**, assign the group **Sales / Is Sale Approver**.
5. Save.

> ⚠️ **Only users with the *Is Sale Approver* group will receive approval emails.** No one else gets notified.

---

## Workflow

```
Salesperson opens quotation
        │
        ▼
[Send for Approval] button clicked
        │  → Email sent to all Sale Approvers
        │  → approval_requested = True
        │  → Standard "Send" button hidden
        ▼
Approver logs in → sees [Approve] / [Reject] buttons
        │
   ┌────┴────┐
   ▼         ▼
Approve    Reject
   │         │
   │         └─► approval_requested = False
   │             Salesperson notified to revise
   │
   ▼
approval_done = True  (set automatically)
Standard [Send by Email] button becomes VISIBLE
Salesperson receives "Approved" email notification
        │
        ▼
Salesperson sends quotation to customer  ✔
```

---

## Fields Added to `sale.order`

| Field | Type | Description |
|---|---|---|
| `approval_requested` | Boolean | True after Send for Approval is clicked |
| `approval_done` | Boolean | True after approver clicks Approve |
| `approval_request_date` | Datetime | When approval was requested |
| `approved_by` | Many2one (res.users) | Who approved |
| `approved_date` | Datetime | When approval was granted |

---

## License
LGPL-3
