# HomeMemory User Manual

> **Version Note:** This manual describes the current **HomeMemory** web application interface and workflows. Features and screen layouts may change as the project evolves.

---

## Table of Contents

1. [Introduction to HomeMemory](#1-introduction-to-homememory)
2. [System Requirements and How to Open the Application](#2-system-requirements-and-how-to-open-the-application)
3. [Public Landing Page Navigation](#3-public-landing-page-navigation)
4. [Account Registration](#4-account-registration)
5. [Login and Logout](#5-login-and-logout)
6. [Creating a New Family](#6-creating-a-new-family)
7. [Requesting to Join an Existing Family](#7-requesting-to-join-an-existing-family)
8. [Dashboard Navigation and Overview](#8-dashboard-navigation-and-overview)
9. [Family Workspace and Member Information](#9-family-workspace-and-member-information)
10. [Invitations and Join-Request Approval/Rejection (Admin Only)](#10-invitations-and-join-request-approvalrejection-admin-only)
11. [Adding and Managing Personal and Shared Assets](#11-adding-and-managing-personal-and-shared-assets)
12. [Asset Permissions (Admin vs. Ordinary Member Distinctions)](#12-asset-permissions-admin-vs-ordinary-member-distinctions)
13. [Adding and Managing Maintenance Tasks](#13-adding-and-managing-maintenance-tasks)
14. [Maintenance Statuses and Overdue Tasks](#14-maintenance-statuses-and-overdue-tasks)
15. [Recording and Managing Household Expenses](#15-recording-and-managing-household-expenses)
16. [Understanding Warranty Statuses](#16-understanding-warranty-statuses)
17. [Viewing and Marking Notifications as Read](#17-viewing-and-marking-notifications-as-read)
18. [Session Expiration and Logging Out](#18-session-expiration-and-logging-out)
19. [Important Limitations, Troubleshooting, and Helpful Tips](#19-important-limitations-troubleshooting-and-helpful-tips)
20. [Frequently Asked Questions (FAQ)](#20-frequently-asked-questions-faq)

---

## 1. Introduction to HomeMemory

**HomeMemory** is a family-focused household organization web application. It gives everyone in your household one shared workspace to record home items, schedule servicing and repairs, monitor product warranties, track household expenses, and check automated reminder alerts.

### Key Terms Used in This Manual

- **Family Workspace:** A private shared space belonging to one household. Everything you add (assets, tasks, expenses) stays inside your family workspace.
- **Family Administrator (Admin):** The member who creates a family workspace automatically becomes its Family Administrator. Admins manage invitation codes, approve or reject new join requests, and have extra delete/edit permissions on shared records.
- **Ordinary Family Member:** A family member who joins an existing family workspace using an invitation code. Ordinary members can view family records, create new items, and edit their own items and shared assets (with specific rules explained in [Section 12](#12-asset-permissions-admin-vs-ordinary-member-distinctions)).
- **Shared Family Asset vs. Personal Asset:** Items used by everyone (such as a refrigerator or sofa) can be saved as a **Shared Family Asset**, while individual belongings (such as a personal laptop) can be saved as a **Personal Asset** linked to one member.

---

## 2. System Requirements and How to Open the Application

You do not need any technical knowledge to use HomeMemory once it is running on your computer or local network.

### What You Need

- A modern web browser on desktop, tablet, or mobile (for example, Google Chrome, Microsoft Edge, Firefox, or Safari).
- An active connection to your running HomeMemory frontend and backend servers.

### How to Open HomeMemory

1. Ask your setup host (or follow `docs/SETUP_GUIDE.md` if you are running the project locally) to make sure both the backend server and the frontend app are running.
2. Open your web browser.
3. Go to the local HomeMemory address shown when the frontend starts (by default in local setup: `http://localhost:5173/`).
4. The HomeMemory welcome page loads immediately without requiring you to log in first.

---

## 3. Public Landing Page Navigation

When you visit HomeMemory before signing in (at `/`), you will see the public landing page.

### Top Navigation Bar

- **Desktop / Wide Screen:** Shows **Home**, **Features**, **About**, **Login**, and **Sign Up** (or **Dashboard** if you are already signed in).
- **Mobile / Narrow Screen:** Tap the **☰** menu button in the top corner to open the navigation drawer.

### Sections on the Welcome Page

1. **Hero Section:** Displays the introduction along with **Get Started** (opens Registration), **Login** (opens the Login form), or **Open Dashboard** if you are already signed in.
2. **Sample Dashboard Preview:** Shows a static sample layout (`Sample Household`) so visitors can preview what the dashboard looks like before creating an account. *(Note: The preview uses fixed demonstration numbers and is not live data.)*
3. **Why HomeMemory? / Features / How It Works / About HomeMemory:** Explains household organization problems, core modules, and quick links to **Get Started** or **Login**.

> **[Screenshot 1 — Public Landing Page (`/`)]**
> - **What the screenshot should show:** The top navigation bar, hero section with **Get Started** and **Login** buttons, and the **Sample Dashboard Preview** card (`Sample Household`).
> - **Caption:** *Figure 1: HomeMemory public welcome page showing navigation links, action buttons, and the static sample dashboard preview.*

---

## 4. Account Registration

Every household member should register their own personal account before joining or creating a family workspace.

### Steps to Create an Account

1. From the welcome page, click **Get Started** or **Sign Up** (or click **Create an account** at the bottom of the Login screen).
2. Fill in the registration form:
   - **First name:** Your first name (optional, recommended so family members recognize you).
   - **Last name:** Your last name (optional).
   - **Username** *(required)*: A unique login username.
   - **Email address** *(required)*: A valid email address (for example, `name@example.com`).
   - **Password** *(required)*: Choose a strong password that satisfies the application's password rules.
   - **Family role** *(required)*: Select **Father**, **Mother**, **Son**, or **Daughter** (defaults to **Son**).
3. Click **Create account**.
4. Once registration succeeds, a confirmation message appears and HomeMemory takes you to the **Login** screen so you can sign in.

*(If an error banner appears—for example, if the username or email is already taken or the password is too weak—adjust your entry and submit again.)*

---

## 5. Login and Logout

### How to Log In

1. Open the Login screen (`/login`) via **Login** on the welcome page or after registering.
2. Enter your **Username** and **Password**.
3. Click **Sign in to HomeMemory**.
4. After signing in:
   - If you already belong to a family, your **Overview** dashboard opens automatically.
   - If you do not belong to a family yet, the **Welcome to HomeMemory** family setup screen opens instead.

> **[Screenshot 2 — Login and Registration Screens (`/login`, `/register`)]**
> - **What the screenshot should show:** The clean **Create your account** form (including **First name**, **Last name**, **Username**, **Email address**, **Password**, and **Family role** selector) or the **Welcome home** login form without active credential text.
> - **Caption:** *Figure 2: Account registration and login screens used by household members to sign in to HomeMemory.*

### How to Log Out

- **From the Dashboard:** Click the **Logout** button in the top-right corner of the top bar.
- **From the Family Setup Screen:** Click **Logout** at the bottom of the onboarding card.

Logging out signs you out cleanly and clears your session across open browser tabs. See [Section 18](#18-session-expiration-and-logging-out) for full session details.

---

## 6. Creating a New Family

If you are the first person in your household to use HomeMemory, create a new family workspace. **The person who creates the family automatically becomes the Family Administrator.**

1. Log in with your newly registered account.
2. On the **Welcome to HomeMemory** onboarding screen, look at the top section labeled **Create a New Family Space**.
3. Enter your household name in the input box (for example, `Sharma Family`).
4. Click **Create Family Space**.
5. HomeMemory creates the family workspace and opens your main dashboard right away.

---

## 7. Requesting to Join an Existing Family

If another person in your household has already created the family workspace, ask them (the Family Administrator) for an invitation code before joining.

1. Log in with your own account (you must not already belong to another family).
2. On the **Welcome to HomeMemory** onboarding screen, scroll to **Or Join an Existing Family Space**.
3. Paste or type the **32-character invitation code** provided by your Family Administrator.
4. Click **Request to Join**.
5. A confirmation message appears below the button confirming that your join request has been sent.
6. Wait for your Family Administrator to **Approve** your request on their **Family** page.

> **Important:** While your request is waiting for approval, you will remain on the onboarding screen. **After your Family Administrator approves your request, refresh your browser page (or click Logout and log in again)** so HomeMemory reloads your profile and opens the family dashboard.

> **[Screenshot 3 — No-Family Onboarding Screen (`/dashboard`)]**
> - **What the screenshot should show:** The **Welcome to HomeMemory** card displaying the **Create a New Family Space** form, the **Or Join an Existing Family Space** invitation-code input with **Request to Join**, and the **Logout** button.
> - **Caption:** *Figure 3: Onboarding screen shown to authenticated users who have not yet created or joined a family workspace.*

---

## 8. Dashboard Navigation and Overview

Once you belong to a family, signing in opens the main HomeMemory workspace.

### Navigation Shell (Sidebar and Top Bar)

- **Left Sidebar:**
  - **Brand Logo (`HomeMemory`):** Click anytime to return to **Overview**.
  - **Workspace Pill:** Displays your family name and clicking it opens the **Family** page.
  - **Navigation Menu:** Switch between **Overview**, **Family**, **My assets**, **Maintenance**, **Expenses**, **Warranties**, and **Notifications** (shows an unread count badge when new alerts exist).
  - **Bottom User Pill:** Displays your name and role.
- **Mobile / Tablet Menu:** On screens narrower than `992px`, tap **☰** in the top-left corner to slide open the sidebar navigation, and **✕** or outside the menu to close it.
- **Top Bar:** Displays today's date, `Hello, {First Name}`, the **Notifications** bell icon (with a red dot when unread alerts exist), your profile summary pill, and **Logout**.

### What You See on the Overview Page

1. **Home analytics (3 clickable cards):**
   - **Assets:** Total household items (`shared` vs. `personal` counts). Click to open **My assets**.
   - **Expenses:** Total recorded spending (`₹`) and entry count. Click to open **Expenses**.
   - **Tasks:** Number of open maintenance tasks (`Pending` plus `In Progress`), completed count, and total tasks. Click to open **Maintenance**.
2. **Warranty coverage:** Progress bar showing how many assets have active warranty protection, plus quick **Expired Warranties** and **Expiring Soon** (within 30 days) summary cards. Click the coverage card to open **Warranties**, or click **Expired Warranties** / **Expiring Soon** to open **Warranties** pre-filtered to that status.
3. **Assets by category:** Bar chart breaking down items across Electronics, Appliances, Furniture, Vehicles, and Other.
4. **Maintenance Completion Rate:** Percentage gauge showing completed tasks vs. open tasks.
5. **Featured Family Assets:** Card showcase with **‹** / **›** arrows and page buttons (1–5) to browse family items.
6. **AI Home Insights:** Rule-based summary cards highlighting overdue maintenance tasks, tasks due within 7 days, warranties expiring within 30 days, and total household spending (or an `All Systems Operational` card when everything is up to date). *(See [Section 19](#19-important-limitations-troubleshooting-and-helpful-tips) for how these insights work.)*
7. **Recently Added Assets:** Quick summary table of family items with asset IDs (`#ASSET-<id>`), warranty badges, prices, and a **+ Add Asset ›** button.

> **[Screenshot 4 — Dashboard Overview (`Overview`)]**
> - **What the screenshot should show:** The sidebar navigation, top bar greeting, **Home analytics** cards, **Warranty coverage** bar, **Assets by category** chart, **Maintenance Completion Rate** gauge, **AI Home Insights**, and **Recently Added Assets**.
> - **Caption:** *Figure 4: Main Dashboard Overview summarizing family assets, expenses, maintenance progress, warranty status, and rule-based home insights.*

---

## 9. Family Workspace and Member Information

Click **Family** in the sidebar (or the workspace pill) to open your household directory.

### What All Family Members Can See

- **Workspace Title:** Displays your actual family name (for example, `Sharma Family`, or `Family Workspace` if unavailable).
- **Member Cards:** Shows every member currently in your household with:
  - Role emoji avatar (`👨` Father, `👩` Mother, `🧑` Son, `👧` Daughter, or `👤` fallback)
  - Full name (or username) and family role
  - Number of personal assets linked to that member
  - **View Items** button — clicking it jumps straight to **My assets** filtered to that member's items.

*(Ordinary family members do **not** see invitation-generation buttons or pending join requests on this page.)*

---

## 10. Invitations and Join-Request Approval/Rejection (Admin Only)

Only users with **Family Administrator** status see invitation and membership-approval controls on the **Family** page.

### Generating and Managing an Invitation Code

1. Open the **Family** page.
2. Click **+ Invite Member** in the top-right corner.
3. An **Invitation Code** banner appears showing:
   - The generated 32-character code
   - Expiration date and time
   - Status badge (**Active** or **Deactivated**)
4. Click **Copy Code** to copy the invitation code to your clipboard and share it privately with your family member.
5. If you want to cancel an active code before it expires, click **Deactivate Code**.

### Approving or Rejecting Pending Join Requests

Under **Pending Join Requests**, Family Administrators see requests from users who submitted their family's invitation code and do not currently belong to another family.

For each request showing the applicant's name, `@username`, family role, and request date:

- Click **Approve** to accept them into the family immediately. Their member card is added to the **Family** grid.
- Click **Reject** to decline the request.

*(If an applicant already joined a different family in the meantime, their stale request is hidden automatically so admins only review actionable requests.)*

> **[Screenshot 5 — Family Workspace (Admin View on `Family`)]**
> - **What the screenshot should show:** The family name heading, **+ Invite Member** button, active **Invitation Code** banner with **Copy Code** and **Deactivate Code**, member cards, and **Pending Join Requests** showing **Approve** and **Reject** buttons.
> - **Caption:** *Figure 5: Family Workspace as seen by a Family Administrator managing invitation codes, household members, and pending join requests.*

---

## 11. Adding and Managing Personal and Shared Assets

Open **My assets** from the sidebar to view and manage physical household items under **Family Belongings & Assets**.

### Filtering and Searching Assets

- Use the dropdown filter to switch between **All Assets**, **Shared Family Assets**, or a specific family member.
- Type in **Search assets by name or brand...** to narrow down the table in real time.

### How to Add an Asset

1. Click **+ Add Asset** (on **My assets**, or **+ Add Asset ›** on **Overview**).
2. Complete the **Add New Family Asset** form:
   - **Asset Name** *(required)*
   - **Category** *(required)*: `Electronics`, `Home Appliances`, `Furniture`, `Vehicles`, or `Other`
   - **Ownership Type**: `Personal Asset` or `Shared Family Asset`
   - **Asset Owner** *(visible only to Family Administrators when creating a Personal Asset)*: Choose yourself (`Assign to self`) or assign ownership to another family member.
   - **Purchased By**: Choose `Myself` or another family member.
   - **Brand**, **Purchase Price (₹)**, **Purchase Date**, **Warranty Expiry Date**, and **Notes** *(optional)*.
3. Click **Save Asset**.

### How to Edit or Delete an Asset

- **Edit:** Click **Edit** on an item you are allowed to modify, update fields in **Edit Asset**, and click **Save Changes**.
  - **Changing Ownership Type (Admin Only):** When editing a **Shared Family Asset** or their **own Personal Asset**, a Family Administrator sees the **Ownership Type** dropdown. When converting a **Shared Family Asset** to a **Personal Asset**, the admin must also select **Assign New Personal Owner \***.
- **Delete:** Click **Delete** on an item you are allowed to delete and confirm in the confirmation popup dialog.

---

## 12. Asset Permissions (Admin vs. Ordinary Member Distinctions)

All family members can **view** both **Shared Family Assets** and every member's **Personal Assets**, making it easy to see what the household owns. Editing and deleting follow clear ownership rules:

| Asset Type | Who Can View | Who Can Edit Details | Who Can Convert Shared ↔ Personal | Who Can Delete |
|---|---|---|---|---|
| **Shared Family Asset** | All family members | **All family members** (including ordinary members) | **Family Administrator only** (must assign a personal owner when switching to Personal) | **Family Administrator only** |
| **Your Own Personal Asset** | All family members | **You** (the asset owner) | **Family Administrator only** (if you are the owner AND an admin) | **You** (the asset owner) |
| **Another Member's Personal Asset** | All family members | **Read-only (`View only`)** — **nobody else, not even a Family Administrator, can edit** | **Not allowed in UI** | **Read-only (`View only`)** — **nobody else, not even a Family Administrator, can delete** |

> **Important Note for Family Administrators:** Even as an administrator, another member's **Personal Asset** displays **View only** in **My assets**. Only the personal owner can edit or delete their personal item.

> **[Screenshot 6 — My Assets & Permissions (`My assets`)]**
> - **What the screenshot should show:** The member/ownership filter dropdown, search bar, **+ Add Asset** button, and asset rows showing **Edit**/**Delete** buttons on editable items alongside **View only** on another member's personal asset.
> - **Caption:** *Figure 6: Family Belongings & Assets view illustrating filtering tools and ownership-based action permissions.*

---

## 13. Adding and Managing Maintenance Tasks

Open **Maintenance** from the sidebar to organize servicing, cleaning, and repairs grouped under each household asset.

### Understanding the Maintenance Layout

- **Summary Cards:** Displays counts for **Total Tasks**, **Pending**, **In Progress**, and **Completed**.
- **Search and Status Filters:** Search by asset name or task title, or click status pills: **All**, **Pending**, **In Progress**, **Completed**, and **Overdue**.
- **Collapsible Asset Groups:** Tasks are grouped under their asset card showing the asset's category badge, ownership badge (`Shared Family Asset` or `Personal • <Owner>`), and counts of total, active, completed, and overdue tasks. Click an asset header to collapse or expand its task list.

### How to Add a Maintenance Task

1. Click **+ Add Task** at the top of the **Maintenance** page, or click **+ Add Task** inside a specific asset group header (which preselects that asset automatically).
2. In **Schedule Maintenance Task**, fill in:
   - **Target Asset** *(required)*: Lists only **Shared Family Assets** and your **own Personal Assets**. *(Other members' personal assets do not appear in this list.)*
   - **Task Title** *(required)*
   - **Description** *(optional)*
   - **Due Date** *(required)*
   - **Estimated Cost (₹)** *(optional; `0` is displayed when recorded as `0`)*
3. Click **Create Task**. **Every newly created task starts with status `Pending`.**

### Updating, Completing, and Deleting Tasks

- **Quick Complete / Reopen:** Click the square checkbox to the left of a task title. The checkbox toggles between **Completed** and **Pending**.
- **Edit Details or Set "In Progress":** Click **Edit** on a task row, update any field or change the **Status** dropdown (**Pending**, **In Progress**, or **Completed**), and click **Save Changes**.
- **Delete Task:** Click **Delete** and confirm in the confirmation dialog.

### Maintenance Permissions

- **Shared Family Asset Tasks:** All family members can add tasks, toggle checkboxes, and edit tasks; **only a Family Administrator** sees **Delete** for shared-asset tasks.
- **Your Own Personal Asset Tasks:** You can add, toggle, edit, and delete tasks.
- **Another Member's Personal Asset Tasks:** Read-only across the UI — checkboxes are disabled, **+ Add Task** is hidden on that group, and the row displays **Owner only**.

---

## 14. Maintenance Statuses and Overdue Tasks

| Status / Label | Meaning | How It Is Set or Determined |
|---|---|---|
| **Pending** | Task has not started yet | Default status for every new task; also set by unchecking a Completed task or via **Edit** |
| **In Progress** | Work is currently underway | Must be selected inside the **Edit Maintenance Task** modal using the **Status** dropdown |
| **Completed** | Work is finished | Check the task row checkbox, or select **Completed** in **Edit Maintenance Task** |
| **Overdue** *(red badge)* | Task is past due and unfinished | Shown automatically on **Pending** or **In Progress** tasks whose due date is earlier than today; **Completed** tasks are never marked Overdue |

*(Inside each asset group, unfinished active tasks are listed before completed tasks so urgent work stays at the top.)*

> **[Screenshot 7 — Grouped Maintenance Tasks (`Maintenance`)]**
> - **What the screenshot should show:** The 4 summary cards (**Total Tasks**, **Pending**, **In Progress**, **Completed**), status filter pills including **Overdue**, expanded asset groups with **+ Add Task**, task checkboxes, **Edit**/**Delete** actions, and an **Owner only** badge on another member's personal asset task.
> - **Caption:** *Figure 7: Maintenance page displaying asset-grouped tasks, status filter pills, overdue highlights, and ownership permissions.*

---

## 15. Recording and Managing Household Expenses

Open **Expenses** from the sidebar to view **Household Expense Ledger**.

### Summary Cards

1. **Total Spend:** Combined amount across all logged household expenses and total record count.
2. **This Month:** Total spending and record count for the current local calendar month.
3. **Top Category:** Category with the highest total spend so far.
4. **Average Spend / Filtered Spending:** Shows your average expense amount by default; when search, category, or payer filters are active, switches automatically to **Filtered Spending** showing the matching subtotal and record count.

### Searching, Filtering, and Sorting

- **Search:** Filter by title, notes/description, payer name, or category label.
- **Payer Filter:** Choose **All Members** or a specific family member (including `(You)`).
- **Sort:** Order by **Newest First**, **Oldest First**, **Highest Amount**, or **Lowest Amount**.
- **Category Pills:** Filter by **All**, **⚡ Utilities**, **🛒 Groceries**, **🔧 Maintenance**, **🛠️ Repairs**, **🛋️ Furniture**, or **📦 Other**.
- Click **Clear Filters** anytime filters or non-default sorting are active to reset everything.
- On screens narrower than `768px`, the expense table automatically switches to a stacked mobile card layout.

### How to Add, Edit, or Delete an Expense

1. Click **+ Add Expense**.
2. Fill in **Log Household Expense**:
   - **Expense Title** *(required)*
   - **Category** (`Utilities`, `Maintenance`, `Groceries`, `Repairs`, `Furniture`, `Other`)
   - **Paid By**: Defaults to **Logged-in user (default)** (which saves your own user as payer), or select another family member.
   - **Amount (₹)** *(required; minimum `0.01`)*
   - **Date** *(required; future dates after today are not allowed)*
   - **Description** *(optional)*
3. Click **Save Expense**.

### Expense Permissions

- **View & Create:** Every family member can view all household expenses and add new expense records.
- **Edit:** Only the member recorded as **Paid By** or a **Family Administrator** sees **Edit** on a row.
- **Delete:** Only a **Family Administrator** sees **Delete**; rows where an ordinary member is neither the payer nor an admin display **View only**.

> **[Screenshot 8 — Household Expense Ledger (`Expenses`)]**
> - **What the screenshot should show:** The 4 summary cards (**Total Spend**, **This Month**, **Top Category**, **Average Spend**), search/payer/sort/category controls, `(You)` payer badge, and **Edit**/**Delete** vs. **View only** actions.
> - **Caption:** *Figure 8: Household Expense Ledger displaying summary metrics, filtering controls, and payer/admin permissions.*

---

## 16. Understanding Warranty Statuses

Open **Warranties** from the sidebar to see **Warranty Management**. This page lists every registered family asset in one table (`PRODUCT`, `BRAND`, `EXPIRATION DATE`, `DAYS REMAINING`, `STATUS`).

You can also jump here directly from the **Overview** page:
- Clicking the **Expired Warranties** alert card opens **Warranties** with the **Expired** filter already applied.
- Clicking the **Expiring Soon** alert card opens **Warranties** with the **Expiring Soon** filter already applied.

### Searching and Filtering Warranties

When your family has at least one tracked asset, **Warranty Management** provides tools above the table to narrow down results:

- **Search Bar (`Search by product or brand...`):** Filter warranties in real time by product name or brand.
- **Status Filter Pills:** Filter by **All**, **Active**, **Expiring Soon**, **Expired**, or **No Date Added** (each pill shows the matching asset count in parentheses).
- **Result Count:** Displays `Showing X of Y assets` (or `Showing X of Y asset`) comparing the filtered results against total family assets.
- **Clear Filters:** Appears whenever a search query or a non-`All` status filter is active; click it to clear the search box and reset the status filter to **All**.
- **Empty States:**
  - If your family has no assets recorded yet, the table displays: `No assets tracked yet. Add assets to monitor warranty expiration dates.`
  - If assets exist but none match your current search text or selected status filter, an empty-state message appears (`No warranties match your current search or filter.`) along with a **Clear Filters** button.

### Warranty Status Calculations

Warranty statuses are calculated directly from each asset's **Warranty Expiry Date** compared against today's local date:

| Status Badge | Color | Condition | What `DAYS REMAINING` Shows |
|---|---|---|---|
| **Active** | Green | Expiry date is **more than 30 days** in the future | Remaining day count (for example, `180 days`) |
| **Expiring Soon** | Amber | Expiry date is **today through 30 days** from today | Remaining day count (`0 days` to `30 days`) |
| **Expired** | Red | Expiry date is **earlier than today** | How long ago it expired (for example, `12 days ago`) |
| **No Date Added** | Neutral gray | No warranty expiry date was saved on the asset | `—` |

To update or add a warranty date, go to **My assets** and click **Edit** on that asset (if you have edit permission for that item).

> **[Screenshot 9 — Warranty Management (`Warranties`)]**
> - **What the screenshot should show:** The Warranty Management search bar, result count, status filter pills (**All**, **Active**, **Expiring Soon**, **Expired**, **No Date Added**), and table with columns **PRODUCT**, **BRAND**, **EXPIRATION DATE**, **DAYS REMAINING**, and **STATUS** covering multiple warranty states.
> - **Caption:** *Figure 9: Warranty Management page showing search and status filter controls alongside asset expiration dates, remaining days, and color-coded coverage status.*

---

## 17. Viewing and Marking Notifications as Read

Open **Notifications** from the sidebar (or click the **bell icon** in the top bar) to view **Notification Center**.

### How Alerts Appear

- Unread alerts appear with a light green tint, increment the number badge beside **Notifications** in the sidebar, and display a red dot on the top-bar bell icon.
- Maintenance and warranty alerts are created automatically by the system based on task due dates, warranty expiry dates, and household reminder schedules:
  - **Shared Family Assets:** Alerts are delivered to all members in the family.
  - **Personal Assets:** Alerts are delivered only to that asset's owner.

### Marking Notifications as Read

- Click **Mark as Read** next to an unread alert.
- Once read, the alert switches to a white background and displays **✓ Read**.

### Current Notification Limitations

- Notifications must be marked as read **one at a time** — there is no **Mark All as Read** button.
- Once marked as read, there is no **Mark as Unread** option.
- Notifications cannot be deleted from the list.
- There is no manual **Check for Reminders** button inside the web interface.
- Email or SMS push notifications are not sent in the current version; alerts appear inside **Notification Center** in the web app.

> **[Screenshot 10 — Notification Center (`Notifications`)]**
> - **What the screenshot should show:** Unread notification count badge in the sidebar, red dot on the top-bar bell, at least one unread alert with **Mark as Read**, and at least one read alert displaying **✓ Read**.
> - **Caption:** *Figure 10: Notification Center displaying automated maintenance and warranty alerts with individual Mark as Read controls.*

---

## 18. Session Expiration and Logging Out

HomeMemory protects your household data using sign-in tokens that expire automatically after inactivity.

- **Automatic Session Refresh:** While you are actively using HomeMemory, the application refreshes your short-lived access session quietly in the background without interrupting your work.
- **Session Expiration Redirect:** If your sign-in session fully expires while viewing the dashboard, HomeMemory clears your stored login tokens and redirects you to the **Login** screen with a message asking you to sign in again.
- **Multi-Tab Logout Synchronization:** If you open HomeMemory in multiple browser tabs and click **Logout** in one tab, all other open HomeMemory tabs automatically sign out as well so no stale session remains open.
- **Server-Side Sign-Out:** Clicking **Logout** invalidates your refresh token on the server as well as clearing your browser session.

---

## 19. Important Limitations, Troubleshooting, and Helpful Tips

### Important Limitations in HomeMemory

- **No Profile Editing or Password Changing in UI:** You cannot edit your name, email address, phone number, family role, or password from the web interface in this version.
- **No Profile Photo Uploads:** User avatars display your name initial or family role emoji rather than uploaded pictures.
- **No Email Notifications:** Alerts appear only inside **Notification Center** in the web app.
- **No Bulk Read / Delete for Notifications:** Alerts are marked as read individually and remain in your history.
- **Rule-Based AI Home Insights:** **AI Home Insights** on the **Overview** page uses built-in deterministic rules (overdue tasks, upcoming 7-day tasks, 30-day expiring warranties, and total expense totals) rather than an external generative AI chatbot.
- **After Join Approval Refresh:** A user waiting on the onboarding screen after submitting a join request must manually refresh the browser or log back in once approved.
- **Creating "In Progress" Maintenance Tasks:** New maintenance tasks always begin as **Pending**; use **Edit** on the task afterward to switch it to **In Progress**.
- **Expense Date Limit:** Expense dates cannot be set to a future calendar date after today.
- **Admin View-Only Rule on Others' Personal Assets:** Family Administrators cannot edit or delete another member's **Personal Asset** or that item's maintenance tasks in the UI.

### Short Troubleshooting Guide

| Problem | Likely Cause & What to Do |
|---|---|
| **Still stuck on "Welcome to HomeMemory" after Admin clicked Approve** | Your browser still holds the earlier profile status. Refresh the browser page (`F5`) or click **Logout** and sign in again. |
| **Invitation code says invalid or expired** | Codes expire or can be deactivated by the Family Administrator. Ask the Admin to open **Family**, generate a fresh code with **+ Invite Member**, and copy the full 32-character code cleanly without extra words. |
| **Cannot see Edit or Delete on an asset or task** | That item is another member's **Personal Asset** (`View only` / `Owner only`), or you are an ordinary member viewing a **Shared Family Asset** / expense where only the Admin can delete. |
| **Cannot pick a certain appliance in "Target Asset" when adding a task** | Another member owns that item as a **Personal Asset**. Only **Shared Family Assets** and your **own Personal Assets** appear in the task asset dropdown. |
| **No "In Progress" option when creating a new maintenance task** | New tasks always start as **Pending**. Save the task first, then click **Edit** and set **Status** to **In Progress**. |
| **Redirected suddenly to the Login screen** | Your session expired or you logged out in another browser tab. Sign in again to continue. |
| **Page fails to load items ("Loading..." error with Retry button)** | Temporary connection issue or backend server stopped. Check that the backend server is running and click **Retry**. |

### Helpful Tips

- Mark shared appliances (refrigerator, AC, Wi-Fi router, washing machine) as **Shared Family Assets** so any household member can help update details and schedule maintenance.
- Always record a **Warranty Expiry Date** when adding electronics or appliances so **Warranties**, **Overview**, and **Notification Center** can alert you during the 30-day expiration window.
- Use the **Family** page's **View Items** button on any member card to jump straight to that member's items in **My assets**.

---

## 20. Frequently Asked Questions (FAQ)

### 1. Can every family member add items, tasks, and expenses?
Yes. Every member of a family workspace can add **Personal** or **Shared** assets, schedule maintenance tasks on **Shared Family Assets** and their **own Personal Assets**, and record household expenses.

### 2. Why can I see my spouse's or parent's personal laptop, but not edit or delete it?
HomeMemory gives every family member visibility across household belongings so the family knows what exists, while protecting individual ownership. Only the owner of a **Personal Asset** can edit or delete it (or manage its maintenance tasks). Even Family Administrators see **View only** / **Owner only** on another person's personal items.

### 3. Can a Family Administrator make a Personal Asset shared, or assign a Shared Asset to someone?
Yes — with one boundary: a Family Administrator can convert a **Shared Family Asset** into a **Personal Asset** (choosing **Assign New Personal Owner \***), and can convert their **own Personal Asset** into a **Shared Family Asset**. Admins cannot convert another member's personal asset.

### 4. Why can an ordinary member edit a Shared Family Asset, but not delete it?
Allowing all members to update details (such as adding a missing brand, notes, or warranty date) keeps household data accurate, while reserving **Delete** for the Family Administrator prevents accidental removal of shared household records.

### 5. What happens when I click a maintenance task checkbox?
Clicking the checkbox marks a **Pending** or **In Progress** task as **Completed**, or switches a **Completed** task back to **Pending**. To move a task to **In Progress**, click **Edit** on that task and choose **In Progress** under **Status**.

### 6. Why did someone's name disappear from the "Paid By" dropdown or look different?
When adding or editing an expense, **Logged-in user (default)** selects your own account automatically, while the other options list the remaining members in your family.

### 7. How do I change my password, email, or profile picture?
Profile editing, password changes, and profile photo uploads are not available in the current web interface of HomeMemory. Contact your project administrator if an account update is required.

### 8. Why didn't I receive an email reminder for an upcoming warranty expiry?
HomeMemory generates automated reminders inside the application's **Notification Center** (**Notifications** page and top-bar bell icon), not via email.
