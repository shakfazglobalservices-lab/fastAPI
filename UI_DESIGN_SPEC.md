# UI/UX Design Specification - Warehouse POS System

## Design Philosophy

The application will be a **sophisticated, professional enterprise desktop management system** with a modern minimalist aesthetic. The interface should feel like a premium financial/warehouse management platform, not a simple POS or spreadsheet.

## 1. Visual Design System

### 1.1 Color Palette

**Primary Colors:**
- **Navy Deep**: `#1A2847` - Main background, sidebar
- **Slate**: `#2D3E50` - Secondary backgrounds, cards
- **White**: `#FFFFFF` - Text, surfaces
- **Off-White**: `#F5F7FA` - Light surfaces

**Accent Colors:**
- **Teal**: `#00A8A8` - Primary accent, buttons, hover states
- **Teal Light**: `#00D4D4` - Highlights, active states
- **Teal Dark**: `#007A7A` - Pressed states

**Status Colors:**
- **Success**: `#10B981` - Positive, completed
- **Warning**: `#F59E0B` - Attention needed
- **Error**: `#EF4444` - Critical, errors
- **Info**: `#3B82F6` - Information
- **Neutral**: `#9CA3AF` - Inactive, disabled

**Text Colors:**
- **Primary Text**: `#1F2937` - Main text
- **Secondary Text**: `#6B7280` - Helper text
- **Disabled Text**: `#D1D5DB` - Disabled elements
- **Inverse Text**: `#FFFFFF` - Text on dark backgrounds

### 1.2 Typography

```
Font Family: Segoe UI, -apple-system, BlinkMacSystemFont, sans-serif

Sizes:
- Heading 1 (Page Title): 32px, Bold, Primary Text
- Heading 2 (Section): 24px, Semibold, Primary Text
- Heading 3 (Subsection): 18px, Semibold, Primary Text
- Body Large: 15px, Regular, Primary Text
- Body: 13px, Regular, Primary Text
- Body Small: 12px, Regular, Secondary Text
- Label: 12px, Semibold, Secondary Text
- Code: 12px, Monospace, Gray

Line Heights:
- Tight: 1.2
- Normal: 1.5
- Relaxed: 1.75
```

### 1.3 Spacing & Layout

```
Base Unit: 8px

Spacing Scale:
- xs: 4px
- sm: 8px
- md: 16px
- lg: 24px
- xl: 32px
- 2xl: 48px
- 3xl: 64px

Margins & Padding:
- Form fields: 16px padding
- Cards: 24px padding
- Sections: 32px spacing
- Sidebar width: 240px (collapsible to 60px)
```

### 1.4 Borders & Shadows

```
Border Radius:
- Small: 4px (inputs, small elements)
- Medium: 8px (cards, buttons)
- Large: 12px (dialogs, modals)

Shadows:
- Subtle: 0 1px 2px rgba(0,0,0,0.05)
- Light: 0 4px 6px rgba(0,0,0,0.07)
- Medium: 0 10px 15px rgba(0,0,0,0.10)
- Large: 0 20px 25px rgba(0,0,0,0.15)

Borders:
- Divider: 1px solid #E5E7EB
- Input: 1px solid #D1D5DB (focus: 2px solid #00A8A8)
- Card: 1px solid #E5E7EB
```

### 1.5 Components

#### Buttons

**Primary Button** (Main action)
- Background: Teal (#00A8A8)
- Text: White
- Padding: 12px 24px
- Border radius: 8px
- Hover: Teal Light (#00D4D4)
- Pressed: Teal Dark (#007A7A)
- Disabled: Gray background, disabled text

**Secondary Button** (Alternative action)
- Background: Slate (#2D3E50)
- Text: White
- Border: 1px Slate
- Hover: Lighter slate
- Similar hover/pressed/disabled states

**Ghost Button** (Minimal action)
- Background: Transparent
- Text: Teal
- Border: 1px Teal
- Hover: Teal background (10% opacity)

**Danger Button** (Destructive)
- Background: Error red (#EF4444)
- Text: White
- Similar states as primary

#### Input Fields

```
Text Input:
- Height: 40px
- Padding: 10px 12px
- Border: 1px gray, 2px teal on focus
- Border radius: 4px
- Font: 13px
- Placeholder: Secondary gray
- Error state: 2px red border

Select Dropdown:
- Same as text input
- Dropdown arrow on right
- Smooth open/close animation

Checkbox:
- 18x18px
- Teal border, teal bg when checked
- Rounded corners: 4px

Radio Button:
- 18x18px diameter
- Teal border, teal filled when selected
- Circular
```

#### Tables

```
Header:
- Background: Slate (#2D3E50)
- Text: White, bold
- Padding: 12px
- Sticky to top during scroll

Rows:
- Alternating: White / Off-white backgrounds
- Hover: Light teal background
- Selected: Teal (10% opacity) background
- Height: 44px per row
- Border: Subtle divider between rows

Cells:
- Padding: 12px
- Text: Primary gray
- Right-aligned: Numbers (prices, quantities)
- Left-aligned: Names, descriptions
```

#### Cards

```
Container:
- Background: White
- Border: 1px light gray
- Border radius: 8px
- Shadow: Light shadow
- Padding: 20px

Header (optional):
- Background: Off-white
- Border bottom: 1px divider
- Padding: 16px 20px
- Margin: -20px -20px 16px -20px
- Font: Heading 3, semibold
```

#### Dialogs & Modals

```
Overlay:
- Background: Black (40% opacity)
- Covers entire screen
- Dismissible on background click (if safe)

Dialog:
- Background: White
- Border radius: 12px
- Shadow: Large shadow
- Min width: 400px
- Max width: 90vw

Header:
- Padding: 24px
- Font: Heading 2
- Border bottom: 1px divider
- Close button (X) on right

Body:
- Padding: 24px
- Scrollable if content tall

Footer:
- Padding: 16px 24px
- Background: Off-white
- Border top: 1px divider
- Action buttons right-aligned
- Space between buttons: 12px
```

#### Notifications/Toasts

```
Toast:
- Position: Bottom right
- Size: 320px wide, auto height
- Background: White with left border
- Border: 4px left border (green/red/blue based on type)
- Padding: 16px
- Border radius: 8px
- Shadow: Medium shadow
- Auto-dismiss: 5 seconds
- Stack: Multiple toasts above each other

Success: Green left border
Error: Red left border
Warning: Orange left border
Info: Blue left border

Can have:
- Icon (16x16)
- Title (bold)
- Message (regular)
- Action button (optional)
- Close button (X)
```

#### Status Indicators

```
Badge:
- Inline status indicator
- Padding: 4px 10px
- Border radius: 20px
- Font: 11px bold
- Examples:
  - Green bg, white text: "Active"
  - Red bg, white text: "Suspended"
  - Gray bg, gray text: "Pending"

Status Dot (3x3px):
- Placed before status text
- Color matches status
- Can be animated (pulsing for important states)

Connection Indicator (top bar):
- Online: Green dot + "Connected"
- Offline: Red dot + "Offline"
- Syncing: Blue dot + spinner + "Syncing..."
```

## 2. Application Shell

### 2.1 Main Window Layout

```
┌────────────────────────────────────────────────────┐
│  Top Bar: Business Name | Sync Status | User | ⚙️  │
├─────────┬──────────────────────────────────────────┤
│         │                                          │
│ SIDEBAR │          MAIN CONTENT AREA               │
│         │                                          │
│ (240px) │                                          │
│         │                                          │
└─────────┴──────────────────────────────────────────┘
```

### 2.2 Top Bar (Always Visible)

```
Left Section:
- Application logo (16x16px)
- Business name (bold)

Center Section:
- Current page title

Right Section:
- [Sync Status Indicator]
  - Online: Green dot "Connected"
  - Offline: Red dot "Offline Mode"
  - Syncing: Blue spinner "Syncing..."
  
- [Clock/Date]
  - Shows current date and time
  - Updates every minute
  
- [Current User]
  - Avatar (32x32px with initials)
  - Username
  
- [Menu]
  - Settings icon → dropdown menu
  - Profile
  - Backup
  - About
  - Logout
```

### 2.3 Sidebar Navigation

```
Width: 240px (collapsible to 60px)

Header:
- Logo and app name
- Collapse toggle button

Navigation Items (by role):

OWNER/ADMIN:
├─ 📊 Dashboard
├─ 💰 POS / Sales
├─ 📦 Products
├─ 📈 Inventory
├─ 🚚 Supplies
├─ 👥 Customers
├─ 🏢 Suppliers
├─ 💳 Expenses
├─ 📋 Reports
├─ 🔐 Daily Closure
├─ 👤 User Management
└─ ⚙️  Settings

MANAGER:
├─ 📊 Dashboard
├─ 📦 Products
├─ 📈 Inventory
├─ 🚚 Supplies
├─ 👥 Customers
├─ 🏢 Suppliers
├─ 💳 Expenses
├─ 📋 Reports
├─ 🔐 Daily Closure
└─ ⚙️  Settings

SALESPERSON:
├─ 📊 Dashboard
└─ 💰 POS / Sales

Styling:
- Current page: Teal background + white text
- Hover: Light teal background
- Icon: 20x20px, left margin 12px
- Text: 13px, left margin 12px
- Padding: 12px vertical, full width clickable
- Smooth transitions between states
```

## 3. Screen Designs

### 3.1 Login Screen

```
Layout: Center-aligned, full screen background

Background:
- Gradient from navy to slate
- Subtle pattern overlay (optional)

Content Box:
- White background
- Border radius: 12px
- Shadow: Large
- Width: 400px
- Centered on screen

Header:
- Logo (48x48px, centered)
- App name (24px bold)
- Tagline (12px, secondary text)

Form:
- Username field
  * Label: "Username"
  * Input: 100% width, 40px height
  * Placeholder: "Enter your username"
  
- Password field
  * Label: "Password"
  * Input: 100% width, 40px height
  * Placeholder: "••••••••"
  * Show/hide toggle
  
- Remember me checkbox
  * Optional for desktop app
  
- Login button
  * "Login" (primary button, 100% width)
  * Loading state during authentication
  
- Error message
  * Red text above form if login fails
  * Shows specific error (invalid credentials, server error, etc.)
  
- Footer:
  * "v1.0.0" (gray text)
  * Offline indicator if no connection
```

### 3.2 Owner/Admin Dashboard

```
Layout: Grid-based with cards and charts

Header:
- "Dashboard" title
- Quick stat cards in one row:

┌─────────────────────────────────────────────────────┐
│ Today's Sales  │ Gross Profit  │ Operating Exp │ Net │
│   ₦2,450,000   │  ₦1,200,000   │  ₦85,000     │...  │
│  vs ₦1.8M ↑    │  vs ₦890k ↑   │  vs ₦72k ↑   │     │
└─────────────────────────────────────────────────────┘

Main Grid (3-column layout):

Row 1:
┌─ Sales Overview (Chart) ──┬─ Payment Methods (Chart) ─┐
│                            │                           │
│ Area chart: Last 7 days    │ Pie chart:                │
│ Sales by day               │ Cash / Transfer / POS     │
└────────────────────────────┴───────────────────────────┘

Row 2:
┌─ Inventory Status ────┬─ Customer Outstanding ──┐
│                       │                         │
│ 3 items low stock     │ Total: ₦1,200,000       │
│ Stock value: ₦5.2M    │ 12 overdue customers    │
│                       │                         │
│ [View Stock] button   │ [View Ledger] button    │
└───────────────────────┴─────────────────────────┘

Row 3:
┌─ Supplier Debt ───────┬─ Recent Transactions ──┐
│                       │                        │
│ Total: ₦890,000       │ [Transaction list]     │
│ 3 suppliers           │ Sale INV001           │
│                       │ Supply S001           │
│ [Pay] button          │ Expense EXP001        │
└───────────────────────┴────────────────────────┘

Sidebar (if space):
- Sync status
- Quick links
- Notifications
```

### 3.3 POS / Sales Terminal

```
Layout: Two-panel design for speed

LEFT PANEL (Product Selection):
┌────────────────────────────┐
│ [Search...] [🔍] [📱 Scan] │  ← Search/scan product
├────────────────────────────┤
│ Category: [All ▼]          │  ← Filter by category
├────────────────────────────┤
│ ┌─ Product Results ──────┐ │
│ │ Product Name  │ Stock  │ │
│ │ Beverage A    │ 150pc  │ │  ← Product list
│ │ Beverage B    │ 240pc  │ │
│ │ Snack Pack    │ 45pk   │ │
│ └────────────────────────┘ │
└────────────────────────────┘

RIGHT PANEL (Shopping Cart):
┌──────────────────────────────┐
│ Customer: [Walk-in ▼]        │  ← Select customer
├──────────────────────────────┤
│ ┌─ Cart Items ────────────┐  │
│ │ Product │ Unit │ Qty │ Price │  ← Cart header
│ │ Bev A   │ pc   │ 5  │ 4,250  │
│ │ Bev B   │ pk   │ 2  │18,000  │  ← Cart items
│ │ Snack   │ pk   │ 1  │ 8,500  │
│ │        [✕] [Edit]        │  ← Row actions
│ └─────────────────────────┘  │
├──────────────────────────────┤
│ Subtotal:      ₦30,750        │
│ Discount:      ₦0             │
│ ─────────────────────────────│
│ Total:         ₦30,750        │
├──────────────────────────────┤
│ Payment Method:               │
│ ☑ Cash  ☐ Transfer          │  ← Payment options
│ ☐ POS   ☐ Credit            │
├──────────────────────────────┤
│ Amount Paid: [          ] ₦   │
│ Change:      ₦0               │
├──────────────────────────────┤
│ [Clear Cart]  [Complete Sale] │  ← Action buttons
└──────────────────────────────┘
```

### 3.4 Product Registration

```
Layout: Multi-step form with preview

Header:
- "Register New Product"
- Step indicator: 1 of 6

Form sections (expandable):

[1] PRODUCT INFORMATION
  ☐ Product Name: [____________]
  ☐ SKU/Barcode:  [____________]
  ☐ Category:     [All Products ▼]
  ☐ Description:  [________________________]

[2] INVENTORY UNIT
  ☐ Base Unit: [Piece ▼]
  ⓘ "This is your smallest inventory unit"

[3] PURCHASE UNITS
  ☐ Purchase Unit: [Pack ▼]
  ☐ Conversion: 1 Pack = [12] Pieces
  
  [+ Add More Purchase Units]

[4] SELLING UNITS
  ☐ Selling Unit 1: [Pack]
    - Enabled for sales: ☑
    
  ☐ Selling Unit 2: [Half-pack]
    - Conversion: 1 Half-pack = [6] Pieces
    - Enabled for sales: ☑
    
  ☐ Selling Unit 3: [Piece]
    - Conversion: 1 Piece = [1] Pieces
    - Enabled for sales: ☑
    
  [+ Add Selling Unit]

[5] SELLING PRICES
  ┌─────────────────────────────────┐
  │ Unit    │ Price  │ Min Price    │
  │ Pack    │ 18,000 │ 17,000 (opt) │
  │ 1/2 pk  │ 9,500  │ 9,000  (opt) │
  │ Piece   │ 850    │ 800    (opt) │
  └─────────────────────────────────┘

[6] OPENING STOCK
  ☐ Opening Quantity: [100] [Pack ▼]
  ☐ Actual Cost per Pack: [₦12,000]
  
  Calculated:
  → Equivalent: 1,200 Pieces
  → Cost per Piece: ₦1,000
  → Total Value: ₦1,200,000

Preview (Right side, sticky):
┌─ PREVIEW ─────────────────┐
│ Product: Beverage A       │
│ SKU: BEV001               │
│ Category: Beverages       │
│                           │
│ Units:                    │
│ • Pack = 12 Pieces        │
│ • 1/2 pk = 6 Pieces       │
│ • Piece = 1 Piece         │
│                           │
│ Prices:                   │
│ • Pack: ₦18,000           │
│ • 1/2 pk: ₦9,500          │
│ • Piece: ₦850             │
│                           │
│ Opening Stock:            │
│ • 100 Packs               │
│ • 1,200 Pieces total      │
│ • Value: ₦1,200,000       │
│                           │
│ Created by: [User Name]   │
└───────────────────────────┘

Buttons (bottom):
[Cancel]  [Previous]  [Next]  [Save Product]
```

### 3.5 Inventory View

```
Layout: Table with filters and actions

Header:
- "Inventory Stock Balances"
- Filters: Category [All ▼] | Status [All ▼]
- Search: [Search product...]

Table:
┌──────────────────────────────────────────────────────┐
│ Product │ Category │ Stock │ Value  │ Reorder │ [⋮]  │
├──────────────────────────────────────────────────────┤
│ Bev A   │ Drinks   │ 1,200 │₦900k  │ 500     │ [⋮]  │
│ Bev B   │ Drinks   │ 2,400 │₦1.4M  │ 1,000   │ [⋮]  │
│ Snack   │ Snacks   │ 150   │₦42k   │ 100     │ [⋮]  │
│ 🔔 Low! │          │       │        │         │      │
└──────────────────────────────────────────────────────┘

Row Actions (hover):
- View History (stock movements)
- Adjust Stock
- Physical Count
- View Product Details

Sidebar:
- Total inventory value: ₦2,342,000
- Low stock items: 3
- Out of stock: 0
- [Stock Take] button
- [Import from CSV] button
```

### 3.6 Reports View

```
Layout: Report selector + customizable viewer

Left Panel (Report Types):
┌─────────────────────┐
│ SALES REPORTS       │
│ ┌─ Sales Summary   │
│ ├─ Salesperson Perf│
│ ├─ Payment Methods │
│ └─ Top Products    │
│                     │
│ INVENTORY REPORTS   │
│ ├─ Stock Valuation │
│ ├─ Stock Movement  │
│ ├─ Low Stock       │
│ └─ Obsolete Stock  │
│                     │
│ FINANCIAL REPORTS   │
│ ├─ Gross Profit    │
│ ├─ P & L Statement │
│ ├─ Cash Flow       │
│ └─ Expense Summary │
│                     │
│ CUSTOMER REPORTS    │
│ ├─ Outstanding     │
│ ├─ Payment History │
│ └─ Top Customers   │
│                     │
│ SUPPLIER REPORTS    │
│ ├─ Debt Summary    │
│ ├─ Payment History │
│ └─ Supplier Perf   │
└─────────────────────┘

Right Panel (Report Viewer):
┌────────────────────────────────┐
│ Sales Summary Report           │
│                                │
│ Date Range:                    │
│ [From: Dec 1 ▼] [To: Dec 12 ▼]│
│                                │
│ [Refresh] [Export PDF] [Export CSV]
│                                │
│ Chart:                         │
│ [Sales by Day - Area Chart]    │
│                                │
│ Summary Table:                 │
│ ┌─────────────────────────────┐
│ │ Metric        │ Amount      │
│ │ Total Sales   │ ₦2,450,000  │
│ │ Total Returns │ ₦120,000    │
│ │ Net Sales     │ ₦2,330,000  │
│ │ COGS          │ ₦1,180,000  │
│ │ Gross Profit  │ ₦1,150,000  │
│ │ Profit %      │ 49.4%       │
│ └─────────────────────────────┘
│                                │
│ Sales by Payment Method:       │
│ [Pie Chart]                    │
│                                │
│ [Print]  [Email]  [Schedule]  │
└────────────────────────────────┘
```

### 3.7 Daily Closure

```
Layout: Multi-stage workflow with reconciliation

Stage 1: RECONCILIATION
┌──────────────────────────────────┐
│ Daily Reconciliation             │
│ Date: December 12, 2024          │
│                                  │
│ CASH:                            │
│ Expected: ₦1,200,000             │
│ Actual:   [Enter amount] ₦       │
│ Variance: Calculating...         │
│                                  │
│ BANK TRANSFERS:                  │
│ Expected: ₦800,000               │
│ Received: [Auto-populated] ₦     │
│ Variance: ₦0                     │
│                                  │
│ POS/CARD:                        │
│ Expected: ₦450,000               │
│ Terminal Report: [Enter] ₦       │
│ Variance: Calculating...         │
│                                  │
│ [Next: Review]  [Cancel]         │
└──────────────────────────────────┘

Stage 2: REVIEW
┌──────────────────────────────────┐
│ Daily Summary Review             │
│                                  │
│ SALES SUMMARY:                   │
│ • Total sales: ₦2,450,000        │
│ • Returns: ₦120,000              │
│ • Net sales: ₦2,330,000          │
│                                  │
│ COLLECTIONS:                     │
│ • Cash sales: ₦1,200,000         │
│ • Credit payments: ₦180,000      │
│ • Total collected: ₦1,380,000    │
│                                  │
│ OUTSTANDING BALANCES:            │
│ • Customer outstanding: ₦950,000 │
│ • 12 customers with balance      │
│ • Largest: ₦250,000              │
│                                  │
│ INVENTORY:                       │
│ • 3 low stock alerts             │
│ • No out-of-stock items          │
│                                  │
│ [Previous: Reconcile]  [Next: Authorize]
└──────────────────────────────────┘

Stage 3: AUTHORIZATION
┌──────────────────────────────────┐
│ Authorize Daily Closure          │
│                                  │
│ All reconciliation complete ✓    │
│                                  │
│ Closing Notes:                   │
│ [________________________________]
│                                  │
│ Authorized by:                   │
│ [Manager/Owner - Automatic]      │
│                                  │
│ [◀ Back]  [Cancel]  [Finalize]   │
└──────────────────────────────────┘

Stage 4: COMPLETED
┌──────────────────────────────────┐
│ ✓ Closure Completed              │
│                                  │
│ Date: December 12, 2024          │
│ Finalized: 06:30 PM              │
│ By: John Manager                 │
│                                  │
│ Sync Status: Queued              │
│ (Will sync when internet online) │
│                                  │
│ [View Report]  [Start New Day]   │
└──────────────────────────────────┘
```

## 4. Interface Responsiveness

### 4.1 Supported Screen Sizes

The application should work on these Windows desktop resolutions:

```
1366 × 768   (Laptop)
1440 × 900   (Common desktop)
1920 × 1080  (Full HD)
2560 × 1440  (High DPI)
```

**Design Rules:**
- Sidebar collapses on < 1200px width
- Tables become scrollable on small widths
- Font sizes never drop below 12px
- Touch-friendly minimums: 44x44px for buttons
- No fixed-width content that causes horizontal scrolling

### 4.2 Adaptive Layouts

**Large Screens (1920+):**
- 3-4 column grid layouts
- Full sidebar always visible
- Multiple panels side-by-side

**Medium Screens (1366-1920):**
- 2-3 column grid layouts
- Collapsible sidebar option
- Primary content area wider

**Smaller Screens (< 1366):**
- Single column, stacked layouts
- Sidebar collapses to icon bar
- Modals for complex content
- Tables become cards on mobile-like sizes

## 5. Accessibility & Usability

### 5.1 Keyboard Navigation

- Tab: Navigate between elements
- Enter: Confirm selections
- Escape: Close dialogs
- Ctrl+S: Save
- Ctrl+P: Print
- Ctrl+E: Export

### 5.2 Color Contrast

- Minimum WCAG AA compliance (4.5:1 ratio)
- Status colors not used as sole indicator
- Icon + label combinations

### 5.3 Focus Indicators

- Clear blue focus outline (2px)
- Visible on all interactive elements
- Not just color change

## 6. Animation & Transitions

### 6.1 Timing

```
Fast transitions: 150ms
- Button hover, state changes

Medium transitions: 300ms
- Sidebar collapse, panel slides

Slow transitions: 500ms
- Modal open/close, complex layouts
```

### 6.2 Easing

- **Ease-in-out**: Primary animations (smooth, natural)
- **Ease-out**: Entrance animations (quick, responsive)
- **Linear**: Progress indicators

## 7. Error & Empty States

### 7.1 Error States

```
Input Error:
- Red 2px border
- Error message below (12px red text)
- Clear indication of issue

Page Error:
- Large error icon (48x48px)
- Error headline (24px)
- Explanation (13px secondary text)
- Action button to resolve
```

### 7.2 Empty States

```
No Results:
- Large icon (empty box illustration)
- "No data available" headline
- Context-specific message
- Call to action if applicable
```

---

**End of UI Design Specification**

This design system ensures the application will be:
- **Professional**: Modern, cohesive aesthetic
- **Usable**: Clear information hierarchy
- **Accessible**: WCAG compliant
- **Responsive**: Works on common screen sizes
- **Consistent**: Reusable components
- **Performant**: Smooth animations
