"""
==============================================
  Internationalization (i18n) - Bilingual Support
==============================================
Provides Arabic/English localization with:
- Translation lookup via t(key)
- Language toggle with observer pattern
- RTL/LTR layout helpers for Tkinter
"""

# ====== Global State ======
_current_lang = "ar"
_change_callbacks = []

# ====== Translation Dictionary ======
TRANSLATIONS = {
    # ---- App-level ----
    "app_title": {"ar": "نظام إدارة الكافتيريا", "en": "Cafeteria Management System"},
    "app_title_login": {"ar": "نظام إدارة الكافتيريا - تسجيل الدخول", "en": "Cafeteria Management System - Login"},
    "cafeteria": {"ar": "كافتيريا", "en": "Cafeteria"},
    "lang_toggle": {"ar": "EN", "en": "AR"},
    "currency": {"ar": "ل.س", "en": "SYP"},

    # ---- Login ----
    "login_title": {"ar": "نظام الكافتيريا", "en": "Cafeteria System"},
    "login_subtitle": {"ar": "تسجيل الدخول", "en": "Sign In"},
    "username": {"ar": "اسم المستخدم:", "en": "Username:"},
    "password": {"ar": "كلمة المرور:", "en": "Password:"},
    "login_btn": {"ar": "تسجيل الدخول", "en": "Sign In"},
    "login_error_empty": {"ar": "يرجى إدخال اسم المستخدم وكلمة المرور", "en": "Please enter username and password"},
    "login_error_invalid": {"ar": "اسم المستخدم أو كلمة المرور غير صحيحة!", "en": "Invalid username or password!"},

    # ---- Sidebar Navigation ----
    "nav_dashboard": {"ar": "الرئيسية", "en": "Dashboard"},
    "nav_pos": {"ar": "نقطة البيع", "en": "POS"},
    "nav_inventory": {"ar": "المخزون", "en": "Inventory"},
    "nav_reports": {"ar": "التقارير", "en": "Reports"},
    "nav_users": {"ar": "المستخدمين", "en": "Users"},
    "nav_invoicing": {"ar": "الفواتير", "en": "Invoicing"},
    "nav_payroll": {"ar": "الرواتب", "en": "Payroll"},
    "nav_maintenance": {"ar": "الصيانة", "en": "Maintenance"},
    "nav_hospitality": {"ar": "الضيافة", "en": "Hospitality"},

    # ---- Roles ----
    "role_admin": {"ar": "مدير النظام", "en": "System Admin"},
    "role_cashier": {"ar": "كاشير", "en": "Cashier"},
    "role_admin_short": {"ar": "مدير", "en": "Admin"},
    "role_cashier_short": {"ar": "كاشير", "en": "Cashier"},

    # ---- Common Actions ----
    "save": {"ar": "حفظ", "en": "Save"},
    "cancel": {"ar": "إلغاء", "en": "Cancel"},
    "delete": {"ar": "حذف", "en": "Delete"},
    "edit": {"ar": "تعديل", "en": "Edit"},
    "add": {"ar": "إضافة", "en": "Add"},
    "search": {"ar": "بحث", "en": "Search"},
    "refresh": {"ar": "تحديث", "en": "Refresh"},
    "close": {"ar": "إغلاق", "en": "Close"},
    "confirm": {"ar": "تأكيد", "en": "Confirm"},
    "success": {"ar": "نجاح", "en": "Success"},
    "error": {"ar": "خطأ", "en": "Error"},
    "warning": {"ar": "تنبيه", "en": "Warning"},
    "yes": {"ar": "نعم", "en": "Yes"},
    "no": {"ar": "لا", "en": "No"},

    # ---- Validation Messages ----
    "price_positive": {"ar": "السعر يجب أن يكون أكبر من صفر", "en": "Price must be greater than zero"},
    "price_invalid": {"ar": "السعر يجب أن يكون رقماً صحيحاً", "en": "Price must be a valid number"},
    "qty_positive": {"ar": "الكمية يجب أن تكون أكبر من صفر", "en": "Quantity must be greater than zero"},
    "qty_invalid": {"ar": "الكمية يجب أن تكون رقماً صحيحاً", "en": "Quantity must be a valid number"},
    "field_required": {"ar": "حقل {field} مطلوب", "en": "Field {field} is required"},
    "date_invalid": {"ar": "التاريخ يجب أن يكون بصيغة YYYY-MM-DD", "en": "Date must be in YYYY-MM-DD format"},
    "currency_invalid": {"ar": "المبلغ يجب أن يكون رقماً غير سالب", "en": "Amount must be a non-negative number"},
    "fill_all_fields": {"ar": "يرجى ملء جميع الحقول", "en": "Please fill all fields"},
    "password_min_length": {"ar": "كلمة المرور يجب أن تكون 4 أحرف على الأقل", "en": "Password must be at least 4 characters"},
    "username_exists": {"ar": "اسم المستخدم موجود بالفعل!", "en": "Username already exists!"},

    # ---- Dashboard ----
    "daily_summary": {"ar": "ملخص اليوم", "en": "Daily Summary"},
    "total_revenue": {"ar": "إجمالي الدخل", "en": "Total Revenue"},
    "order_count": {"ar": "عدد الطلبات", "en": "Order Count"},
    "occupied_tables": {"ar": "طاولات مشغولة", "en": "Occupied Tables"},
    "stock_alerts": {"ar": "تنبيهات المخزون", "en": "Stock Alerts"},
    "top_selling_today": {"ar": "الأصناف الأكثر مبيعاً اليوم", "en": "Top Selling Items Today"},
    "low_stock_alerts": {"ar": "تنبيهات المخزون المنخفض", "en": "Low Stock Alerts"},
    "no_sales_today": {"ar": "لا توجد مبيعات اليوم", "en": "No sales today"},
    "all_items_available": {"ar": "جميع الأصناف متوفرة", "en": "All items in stock"},
    "recent_orders": {"ar": "آخر الطلبات", "en": "Recent Orders"},
    "depleted": {"ar": "نفذ", "en": "Out"},
    "unit_count": {"ar": "{qty} وحدة", "en": "{qty} units"},

    # ---- ERP KPIs ----
    "supplier_debt": {"ar": "ديون الموردين", "en": "Supplier Debt"},
    "pending_maintenance": {"ar": "صيانة معلقة", "en": "Pending Maintenance"},
    "payroll_liability": {"ar": "التزامات الرواتب", "en": "Payroll Liability"},

    # ---- POS / Tables ----
    "tables_header": {"ar": "الطاولات", "en": "Tables"},
    "current_order": {"ar": "الطلب الحالي", "en": "Current Order"},
    "menu_header": {"ar": "المنيو", "en": "Menu"},
    "table_empty": {"ar": "فارغة", "en": "Empty"},
    "table_occupied": {"ar": "مشغولة", "en": "Occupied"},
    "table_num": {"ar": "طاولة {num}", "en": "Table {num}"},
    "select_table": {"ar": "اختر طاولة لبدء طلب", "en": "Select a table to start an order"},
    "table_order": {"ar": "طاولة {num} - طلب #{order_id}", "en": "Table {num} - Order #{order_id}"},
    "table_new_order": {"ar": "طاولة {num} - طلب جديد #{order_id}", "en": "Table {num} - New Order #{order_id}"},

    # ---- Menu ----
    "search_placeholder": {"ar": "بحث عن صنف...", "en": "Search items..."},
    "add_item_btn": {"ar": "+ إضافة", "en": "+ Add"},
    "edit_item_btn": {"ar": "تعديل", "en": "Edit"},
    "delete_item_btn": {"ar": "حذف", "en": "Delete"},
    "no_items": {"ar": "لا توجد أصناف", "en": "No items found"},
    "add_item_title": {"ar": "إضافة صنف جديد", "en": "Add New Item"},
    "edit_item_title": {"ar": "تعديل صنف", "en": "Edit Item"},
    "item_name": {"ar": "اسم الصنف:", "en": "Item Name:"},
    "item_name_en": {"ar": "الاسم بالإنجليزية:", "en": "English Name:"},
    "item_price": {"ar": "السعر:", "en": "Price:"},
    "item_category": {"ar": "التصنيف:", "en": "Category:"},
    "item_saved": {"ar": "تم حفظ الصنف بنجاح", "en": "Item saved successfully"},
    "item_updated": {"ar": "تم تعديل الصنف بنجاح", "en": "Item updated successfully"},
    "item_added": {"ar": "تم إضافة الصنف بنجاح", "en": "Item added successfully"},
    "item_deleted": {"ar": "تم حذف الصنف", "en": "Item deleted"},
    "confirm_delete_item": {"ar": "هل أنت متأكد من حذف هذا الصنف؟", "en": "Are you sure you want to delete this item?"},
    "confirm_delete": {"ar": "تأكيد الحذف", "en": "Confirm Delete"},
    "select_item_first": {"ar": "اضغط مرتين على صنف لتحديده", "en": "Double-click an item to select it"},
    "select_item_edit": {"ar": "اضغط مرتين على صنف لتحديده ثم اضغط تعديل", "en": "Double-click an item to select it, then click Edit"},
    "select_item_delete": {"ar": "اضغط مرتين على صنف لتحديده ثم اضغط حذف", "en": "Double-click an item to select it, then click Delete"},

    # ---- Orders ----
    "increase_qty": {"ar": "+ زيادة", "en": "+ More"},
    "decrease_qty": {"ar": "- إنقاص", "en": "- Less"},
    "remove_item": {"ar": "حذف صنف", "en": "Remove"},
    "total_label": {"ar": "الإجمالي: {total} {currency}", "en": "Total: {total} {currency}"},
    "pay_bill": {"ar": "دفع الفاتورة", "en": "Pay Bill"},
    "cancel_order": {"ar": "إلغاء الطلب", "en": "Cancel Order"},
    "select_table_first": {"ar": "يرجى اختيار طاولة أولاً", "en": "Please select a table first"},
    "out_of_stock": {"ar": "نفذ المخزون", "en": "Out of Stock"},
    "item_unavailable": {"ar": "هذا الصنف غير متوفر حالياً!", "en": "This item is currently unavailable!"},
    "select_item_list": {"ar": "يرجى تحديد صنف من القائمة", "en": "Please select an item from the list"},
    "stock_insufficient": {"ar": "لا يمكن زيادة الكمية - المخزون غير كافٍ!", "en": "Cannot increase quantity - insufficient stock!"},
    "no_current_order": {"ar": "لا يوجد طلب حالي", "en": "No current order"},
    "order_empty": {"ar": "الطلب فارغ!", "en": "Order is empty!"},
    "confirm_payment": {"ar": "تأكيد الدفع", "en": "Confirm Payment"},
    "payment_confirm_msg": {"ar": "إجمالي الفاتورة: {total} {currency}\n\nهل تريد تأكيد الدفع؟", "en": "Bill total: {total} {currency}\n\nConfirm payment?"},
    "payment_success": {"ar": "تم الدفع", "en": "Payment Done"},
    "payment_success_msg": {"ar": "تم دفع الفاتورة بنجاح\nالمبلغ: {total} {currency}", "en": "Bill paid successfully\nAmount: {total} {currency}"},
    "payment_error": {"ar": "حدث خطأ أثناء الدفع: {err}", "en": "Payment error: {err}"},
    "confirm_cancel_order": {"ar": "تأكيد الإلغاء", "en": "Confirm Cancellation"},
    "cancel_order_msg": {"ar": "هل أنت متأكد من إلغاء الطلب بالكامل؟", "en": "Are you sure you want to cancel the entire order?"},
    "order_cancelled": {"ar": "تم الإلغاء", "en": "Cancelled"},
    "order_cancelled_msg": {"ar": "تم إلغاء الطلب وإعادة المخزون", "en": "Order cancelled and inventory restored"},
    "cancel_error": {"ar": "حدث خطأ أثناء الإلغاء: {err}", "en": "Cancellation error: {err}"},

    # ---- Column Headers ----
    "col_id": {"ar": "#", "en": "#"},
    "col_name": {"ar": "الاسم", "en": "Name"},
    "col_username": {"ar": "المستخدم", "en": "Username"},
    "col_role": {"ar": "الدور", "en": "Role"},
    "col_created": {"ar": "تاريخ الإنشاء", "en": "Created"},
    "col_table": {"ar": "الطاولة", "en": "Table"},
    "col_items": {"ar": "الأصناف", "en": "Items"},
    "col_total": {"ar": "المبلغ", "en": "Amount"},
    "col_status": {"ar": "الحالة", "en": "Status"},
    "col_time": {"ar": "الوقت", "en": "Time"},
    "col_date": {"ar": "التاريخ", "en": "Date"},
    "col_item_name": {"ar": "الصنف", "en": "Item"},
    "col_qty": {"ar": "الكمية", "en": "Qty"},
    "col_price": {"ar": "السعر", "en": "Price"},
    "col_subtotal": {"ar": "المجموع", "en": "Subtotal"},
    "col_category": {"ar": "التصنيف", "en": "Category"},
    "col_min_qty": {"ar": "الحد الأدنى", "en": "Min Qty"},
    "col_last_updated": {"ar": "آخر تحديث", "en": "Last Updated"},
    "col_order_id": {"ar": "# الطلب", "en": "Order #"},

    # ---- Status Labels ----
    "status_paid": {"ar": "مدفوع", "en": "Paid"},
    "status_cancelled": {"ar": "ملغي", "en": "Cancelled"},
    "status_active": {"ar": "نشط", "en": "Active"},
    "status_available": {"ar": "متوفر", "en": "Available"},
    "status_low": {"ar": "منخفض", "en": "Low"},
    "status_depleted": {"ar": "نفذ", "en": "Depleted"},
    "status_unpaid": {"ar": "غير مدفوع", "en": "Unpaid"},
    "status_partially_paid": {"ar": "مدفوع جزئياً", "en": "Partially Paid"},
    "status_fully_paid": {"ar": "مدفوع بالكامل", "en": "Fully Paid"},
    "status_overdue": {"ar": "متأخر", "en": "Overdue"},
    "status_open": {"ar": "مفتوح", "en": "Open"},
    "status_in_progress": {"ar": "قيد التنفيذ", "en": "In Progress"},
    "status_resolved": {"ar": "تم الحل", "en": "Resolved"},
    "status_closed": {"ar": "مغلق", "en": "Closed"},

    # ---- Inventory ----
    "inventory_header": {"ar": "إدارة المخزون", "en": "Inventory Management"},
    "add_stock": {"ar": "إضافة كمية", "en": "Add Stock"},
    "low_stock_filter": {"ar": "مخزون منخفض", "en": "Low Stock"},
    "show_all": {"ar": "عرض الكل", "en": "Show All"},
    "add_stock_title": {"ar": "إضافة كمية", "en": "Add Stock"},
    "add_stock_for": {"ar": "إضافة كمية لـ: {name}", "en": "Add stock for: {name}"},
    "qty_to_add": {"ar": "الكمية المضافة:", "en": "Quantity to add:"},
    "stock_added": {"ar": "تم إضافة {qty} وحدة لـ {name}", "en": "Added {qty} units to {name}"},
    "inventory_summary": {"ar": "الإجمالي: {total} | منخفض: {low} | نفذ: {empty}", "en": "Total: {total} | Low: {low} | Empty: {empty}"},

    # ---- Reports ----
    "reports_header": {"ar": "التقارير والإحصائيات", "en": "Reports & Analytics"},
    "period_today": {"ar": "اليوم", "en": "Today"},
    "period_week": {"ar": "هذا الأسبوع", "en": "This Week"},
    "period_month": {"ar": "هذا الشهر", "en": "This Month"},
    "paid_orders": {"ar": "الطلبات المدفوعة", "en": "Paid Orders"},
    "total_income": {"ar": "إجمالي الدخل", "en": "Total Income"},
    "cancelled_orders": {"ar": "ملغاة", "en": "Cancelled"},
    "avg_order": {"ar": "متوسط الطلب", "en": "Avg Order"},
    "top_items_period": {"ar": "الأصناف الأكثر مبيعاً في الفترة", "en": "Top Selling Items in Period"},
    "no_sales_period": {"ar": "لا توجد مبيعات في هذه الفترة", "en": "No sales in this period"},
    "report_today": {"ar": "تقرير اليوم - {date}", "en": "Today's Report - {date}"},
    "report_week": {"ar": "تقرير الأسبوع ({start} إلى {end})", "en": "Weekly Report ({start} to {end})"},
    "report_month": {"ar": "تقرير الشهر ({start} إلى {end})", "en": "Monthly Report ({start} to {end})"},

    # ---- Users Management ----
    "users_header": {"ar": "إدارة المستخدمين", "en": "User Management"},
    "add_user_title": {"ar": "إضافة مستخدم جديد", "en": "Add New User"},
    "full_name": {"ar": "الاسم الكامل:", "en": "Full Name:"},
    "username_label": {"ar": "اسم المستخدم:", "en": "Username:"},
    "password_label": {"ar": "كلمة المرور:", "en": "Password:"},
    "role_label": {"ar": "الدور:", "en": "Role:"},
    "add_user_btn": {"ar": "إضافة المستخدم", "en": "Add User"},
    "user_added": {"ar": "تم إضافة المستخدم {name} بنجاح!", "en": "User {name} added successfully!"},
    "registered_users": {"ar": "المستخدمين المسجلين", "en": "Registered Users"},

    # ---- Logout / Close ----
    "logout": {"ar": "تسجيل الخروج", "en": "Logout"},
    "logout_title": {"ar": "تسجيل الخروج", "en": "Logout"},
    "logout_confirm": {"ar": "هل تريد تسجيل الخروج؟", "en": "Do you want to logout?"},
    "close_title": {"ar": "إغلاق", "en": "Close"},
    "close_confirm": {"ar": "هل تريد إغلاق النظام؟", "en": "Do you want to close the system?"},

    # ---- Invoicing Module ----
    "invoicing_header": {"ar": "إدارة الفواتير", "en": "Invoice Management"},
    "new_invoice": {"ar": "فاتورة جديدة", "en": "New Invoice"},
    "record_payment": {"ar": "تسجيل دفعة", "en": "Record Payment"},
    "trader_name": {"ar": "اسم التاجر:", "en": "Trader Name:"},
    "goods_category": {"ar": "تصنيف البضاعة:", "en": "Goods Category:"},
    "due_date": {"ar": "تاريخ الاستحقاق:", "en": "Due Date:"},
    "notes": {"ar": "ملاحظات:", "en": "Notes:"},
    "total_amount": {"ar": "المبلغ الإجمالي", "en": "Total Amount"},
    "amount_paid": {"ar": "المدفوع", "en": "Amount Paid"},
    "balance_due": {"ar": "المتبقي", "en": "Balance Due"},
    "inv_total_debt": {"ar": "إجمالي الديون", "en": "Total Debt"},
    "inv_paid_month": {"ar": "المدفوع هذا الشهر", "en": "Paid This Month"},
    "inv_overdue_count": {"ar": "فواتير متأخرة", "en": "Overdue Invoices"},
    "payment_amount": {"ar": "مبلغ الدفعة:", "en": "Payment Amount:"},
    "payment_recorded": {"ar": "تم تسجيل الدفعة بنجاح", "en": "Payment recorded successfully"},
    "invoice_saved": {"ar": "تم حفظ الفاتورة بنجاح", "en": "Invoice saved successfully"},
    "invoice_items": {"ar": "بنود الفاتورة", "en": "Invoice Items"},
    "payment_history": {"ar": "سجل المدفوعات", "en": "Payment History"},
    "item_description": {"ar": "الوصف:", "en": "Description:"},
    "item_quantity": {"ar": "الكمية:", "en": "Quantity:"},
    "unit_cost": {"ar": "سعر الوحدة:", "en": "Unit Cost:"},
    "add_row": {"ar": "+ بند", "en": "+ Row"},
    "remove_row": {"ar": "- حذف بند", "en": "- Remove Row"},
    "col_trader": {"ar": "التاجر", "en": "Trader"},
    "col_goods_cat": {"ar": "التصنيف", "en": "Category"},
    "col_paid": {"ar": "المدفوع", "en": "Paid"},
    "col_balance": {"ar": "المتبقي", "en": "Balance"},
    "col_due_date": {"ar": "الاستحقاق", "en": "Due Date"},
    "col_description": {"ar": "الوصف", "en": "Description"},
    "col_unit_cost": {"ar": "سعر الوحدة", "en": "Unit Cost"},
    "col_amount": {"ar": "المبلغ", "en": "Amount"},
    "col_payment_date": {"ar": "تاريخ الدفع", "en": "Payment Date"},
    "col_notes": {"ar": "ملاحظات", "en": "Notes"},
    "select_invoice": {"ar": "اختر فاتورة", "en": "Select an invoice"},
    "no_invoices": {"ar": "لا توجد فواتير", "en": "No invoices found"},
    "filter_all": {"ar": "الكل", "en": "All"},

    # ---- Payroll Module ----
    "payroll_header": {"ar": "إدارة الرواتب", "en": "Payroll Management"},
    "employees_tab": {"ar": "الموظفين", "en": "Employees"},
    "payments_tab": {"ar": "المدفوعات", "en": "Payments"},
    "employee_name": {"ar": "اسم الموظف:", "en": "Employee Name:"},
    "employee_role": {"ar": "المنصب:", "en": "Role:"},
    "base_salary": {"ar": "الراتب الأساسي:", "en": "Base Salary:"},
    "payment_cycle": {"ar": "دورة الدفع:", "en": "Payment Cycle:"},
    "cycle_daily": {"ar": "يومي", "en": "Daily"},
    "cycle_weekly": {"ar": "أسبوعي", "en": "Weekly"},
    "cycle_monthly": {"ar": "شهري", "en": "Monthly"},
    "add_employee": {"ar": "إضافة موظف", "en": "Add Employee"},
    "edit_employee": {"ar": "تعديل موظف", "en": "Edit Employee"},
    "toggle_active": {"ar": "تفعيل/تعطيل", "en": "Toggle Active"},
    "employee_added": {"ar": "تم إضافة الموظف بنجاح", "en": "Employee added successfully"},
    "employee_updated": {"ar": "تم تعديل بيانات الموظف", "en": "Employee updated successfully"},
    "record_salary": {"ar": "تسجيل دفعة راتب", "en": "Record Salary Payment"},
    "select_employee": {"ar": "اختر موظف:", "en": "Select Employee:"},
    "period_start": {"ar": "بداية الفترة:", "en": "Period Start:"},
    "period_end": {"ar": "نهاية الفترة:", "en": "Period End:"},
    "salary_recorded": {"ar": "تم تسجيل الدفعة بنجاح", "en": "Salary payment recorded"},
    "total_paid_month": {"ar": "المدفوع هذا الشهر", "en": "Paid This Month"},
    "active_employees": {"ar": "موظفين نشطين", "en": "Active Employees"},
    "col_salary": {"ar": "الراتب", "en": "Salary"},
    "col_cycle": {"ar": "الدورة", "en": "Cycle"},
    "col_active": {"ar": "الحالة", "en": "Status"},
    "col_employee": {"ar": "الموظف", "en": "Employee"},
    "col_period": {"ar": "الفترة", "en": "Period"},
    "col_recorded_by": {"ar": "بواسطة", "en": "Recorded By"},
    "status_active_emp": {"ar": "نشط", "en": "Active"},
    "status_inactive_emp": {"ar": "غير نشط", "en": "Inactive"},

    # ---- Maintenance Module ----
    "maintenance_header": {"ar": "إدارة الصيانة", "en": "Maintenance Management"},
    "new_ticket": {"ar": "طلب صيانة جديد", "en": "New Ticket"},
    "update_status": {"ar": "تحديث الحالة", "en": "Update Status"},
    "ticket_title": {"ar": "العنوان:", "en": "Title:"},
    "ticket_description": {"ar": "الوصف:", "en": "Description:"},
    "ticket_priority": {"ar": "الأولوية:", "en": "Priority:"},
    "ticket_cost": {"ar": "التكلفة:", "en": "Cost:"},
    "priority_low": {"ar": "منخفض", "en": "Low"},
    "priority_medium": {"ar": "متوسط", "en": "Medium"},
    "priority_high": {"ar": "عالي", "en": "High"},
    "priority_critical": {"ar": "حرج", "en": "Critical"},
    "ticket_saved": {"ar": "تم حفظ طلب الصيانة", "en": "Maintenance ticket saved"},
    "ticket_updated": {"ar": "تم تحديث حالة الطلب", "en": "Ticket status updated"},
    "total_tickets": {"ar": "إجمالي الطلبات", "en": "Total Tickets"},
    "open_tickets": {"ar": "طلبات مفتوحة", "en": "Open Tickets"},
    "total_cost": {"ar": "التكلفة الإجمالية", "en": "Total Cost"},
    "critical_count": {"ar": "طلبات حرجة", "en": "Critical Tickets"},
    "col_title": {"ar": "العنوان", "en": "Title"},
    "col_priority": {"ar": "الأولوية", "en": "Priority"},
    "col_cost": {"ar": "التكلفة", "en": "Cost"},
    "col_created_by": {"ar": "بواسطة", "en": "Created By"},
    "col_created_at": {"ar": "تاريخ الإنشاء", "en": "Created At"},
    "col_resolved_at": {"ar": "تاريخ الحل", "en": "Resolved At"},
    "select_ticket": {"ar": "اختر طلب صيانة", "en": "Select a ticket"},
    "new_status": {"ar": "الحالة الجديدة:", "en": "New Status:"},

    # ---- Hospitality Module ----
    "hospitality_header": {"ar": "إدارة الضيافة", "en": "Hospitality Management"},
    "guest_meals_tab": {"ar": "وجبات الضيوف", "en": "Guest Meals"},
    "worker_plans_tab": {"ar": "خطط الوجبات", "en": "Worker Plans"},
    "expense_tab": {"ar": "ملخص المصروفات", "en": "Expense Summary"},
    "guest_name": {"ar": "اسم الضيف:", "en": "Guest Name:"},
    "meal_type": {"ar": "نوع الوجبة:", "en": "Meal Type:"},
    "meal_cost": {"ar": "التكلفة:", "en": "Cost:"},
    "meal_date": {"ar": "التاريخ:", "en": "Date:"},
    "meal_breakfast": {"ar": "فطور", "en": "Breakfast"},
    "meal_lunch": {"ar": "غداء", "en": "Lunch"},
    "meal_dinner": {"ar": "عشاء", "en": "Dinner"},
    "meal_snack": {"ar": "وجبة خفيفة", "en": "Snack"},
    "add_guest_meal": {"ar": "إضافة وجبة ضيف", "en": "Add Guest Meal"},
    "meal_added": {"ar": "تم إضافة الوجبة بنجاح", "en": "Meal added successfully"},
    "worker_name": {"ar": "اسم العامل:", "en": "Worker Name:"},
    "plan_type": {"ar": "نوع الخطة:", "en": "Plan Type:"},
    "daily_allocation": {"ar": "المخصص اليومي:", "en": "Daily Allocation:"},
    "start_date": {"ar": "تاريخ البدء:", "en": "Start Date:"},
    "end_date": {"ar": "تاريخ الانتهاء:", "en": "End Date:"},
    "add_plan": {"ar": "إضافة خطة", "en": "Add Plan"},
    "plan_added": {"ar": "تم إضافة الخطة بنجاح", "en": "Plan added successfully"},
    "log_meal": {"ar": "تسجيل وجبة", "en": "Log Meal"},
    "meal_logged": {"ar": "تم تسجيل الوجبة", "en": "Meal logged"},
    "total_guest_meals": {"ar": "وجبات الضيوف", "en": "Guest Meals"},
    "total_worker_meals": {"ar": "وجبات العمال", "en": "Worker Meals"},
    "total_expenses": {"ar": "إجمالي المصروفات", "en": "Total Expenses"},
    "date_from": {"ar": "من تاريخ:", "en": "From Date:"},
    "date_to": {"ar": "إلى تاريخ:", "en": "To Date:"},
    "col_guest": {"ar": "الضيف", "en": "Guest"},
    "col_meal_type": {"ar": "نوع الوجبة", "en": "Meal Type"},
    "col_meal_date": {"ar": "التاريخ", "en": "Date"},
    "col_worker": {"ar": "العامل", "en": "Worker"},
    "col_plan_type": {"ar": "نوع الخطة", "en": "Plan Type"},
    "col_allocation": {"ar": "المخصص", "en": "Allocation"},
    "col_start": {"ar": "البداية", "en": "Start"},
    "col_end": {"ar": "النهاية", "en": "End"},
    "col_total_cost": {"ar": "التكلفة الكلية", "en": "Total Cost"},
    "active_only": {"ar": "النشطة فقط", "en": "Active Only"},
    "select_plan": {"ar": "اختر خطة", "en": "Select a plan"},
    "plan_daily": {"ar": "يومي", "en": "Daily"},
    "plan_weekly": {"ar": "أسبوعي", "en": "Weekly"},
    "plan_monthly": {"ar": "شهري", "en": "Monthly"},

    # ---- Payroll Advances ----
    "advances_tab": {"ar": "السلف", "en": "Advances"},
    "advance_salfa": {"ar": "سلفة", "en": "Advance"},
    "record_advance": {"ar": "تسجيل سلفة", "en": "Record Advance"},
    "advance_amount": {"ar": "مبلغ السلفة:", "en": "Advance Amount:"},
    "advance_date": {"ar": "تاريخ السلفة:", "en": "Advance Date:"},
    "advance_recorded": {"ar": "تم تسجيل السلفة بنجاح", "en": "Advance recorded successfully"},
    "payment_type": {"ar": "نوع الدفعة:", "en": "Payment Type:"},
    "payment_full": {"ar": "كامل", "en": "Full"},
    "payment_partial": {"ar": "جزئي", "en": "Partial"},
    "payment_advance": {"ar": "سلفة", "en": "Advance"},
    "net_payable": {"ar": "صافي المستحق", "en": "Net Payable"},
    "total_advances": {"ar": "إجمالي السلف", "en": "Total Advances"},
    "undeducted_advances": {"ar": "سلف غير مخصومة", "en": "Undeducted Advances"},
    "deducted": {"ar": "مخصومة", "en": "Deducted"},
    "not_deducted": {"ar": "غير مخصومة", "en": "Not Deducted"},
    "auto_deduction_info": {"ar": "سيتم خصم السلف تلقائياً عند تسجيل الراتب", "en": "Advances will be auto-deducted when recording salary"},
    "deduction_breakdown": {"ar": "تفاصيل الخصم", "en": "Deduction Breakdown"},
    "base_salary_label": {"ar": "الراتب الأساسي", "en": "Base Salary"},
    "total_deductions": {"ar": "إجمالي الخصومات", "en": "Total Deductions"},
    "bonus": {"ar": "مكافأة", "en": "Bonus"},
    "bonus_amount": {"ar": "مبلغ المكافأة:", "en": "Bonus Amount:"},
    "transaction_history": {"ar": "سجل المعاملات", "en": "Transaction History"},
    "employee_detail": {"ar": "تفاصيل الموظف", "en": "Employee Detail"},
    "select_employee_detail": {"ar": "اختر موظف لعرض التفاصيل", "en": "Select an employee to view details"},
    "col_type": {"ar": "النوع", "en": "Type"},
    "col_advance_date": {"ar": "تاريخ السلفة", "en": "Advance Date"},
    "col_is_deducted": {"ar": "الحالة", "en": "Status"},

    # ---- Hospitality Orders ----
    "complimentary": {"ar": "مجاملة", "en": "Complimentary"},
    "paid_order": {"ar": "مدفوع", "en": "Paid"},
    "order_type": {"ar": "نوع الطلب:", "en": "Order Type:"},
    "select_table_hosp": {"ar": "اختر طاولة:", "en": "Select Table:"},
    "mandatory_note": {"ar": "الملاحظة مطلوبة للمجاملة", "en": "Note is mandatory for complimentary orders"},
    "add_menu_items": {"ar": "إضافة أصناف", "en": "Add Menu Items"},
    "hospitality_order_saved": {"ar": "تم حفظ طلب الضيافة بنجاح", "en": "Hospitality order saved successfully"},
    "no_items_selected": {"ar": "لم يتم اختيار أصناف", "en": "No items selected"},
    "complimentary_note_required": {"ar": "الملاحظة مطلوبة لطلبات المجاملة", "en": "Note is required for complimentary orders"},
    "col_order_type": {"ar": "النوع", "en": "Type"},
    "col_table_num": {"ar": "الطاولة", "en": "Table"},
    "col_note": {"ar": "الملاحظة", "en": "Note"},
    "total_hospitality": {"ar": "إجمالي الضيافة", "en": "Total Hospitality"},
    "hospitality_complimentary": {"ar": "طلبات مجاملة", "en": "Complimentary Orders"},
    "hospitality_paid": {"ar": "طلبات مدفوعة", "en": "Paid Orders"},
    "stock_check_failed": {"ar": "المخزون غير كافٍ لـ {name}", "en": "Insufficient stock for {name}"},
    "new_hospitality_order": {"ar": "طلب ضيافة جديد", "en": "New Hospitality Order"},
    "selected_items": {"ar": "الأصناف المختارة", "en": "Selected Items"},

    # ---- Dashboard Notifications ----
    "notification_low_stock": {"ar": "تنبيه: {count} صنف منخفض المخزون", "en": "Alert: {count} items low on stock"},
    "notification_overdue": {"ar": "تنبيه: {count} فاتورة متأخرة", "en": "Alert: {count} overdue invoices"},
    "notifications": {"ar": "التنبيهات", "en": "Notifications"},
}


# ====== Core Functions ======

def t(key, **kwargs):
    """Translate a key to the current language, with optional format args."""
    entry = TRANSLATIONS.get(key)
    if entry is None:
        return key
    text = entry.get(_current_lang, entry.get("en", key))
    if kwargs:
        try:
            text = text.format(**kwargs)
        except (KeyError, IndexError):
            pass
    return text


def get_lang():
    """Return current language code ('ar' or 'en')."""
    return _current_lang


def set_lang(lang):
    """Set language and notify all callbacks."""
    global _current_lang
    if lang in ("ar", "en"):
        _current_lang = lang
        for cb in _change_callbacks:
            try:
                cb(lang)
            except Exception:
                pass


def toggle_lang():
    """Toggle between Arabic and English. Returns new language."""
    new_lang = "en" if _current_lang == "ar" else "ar"
    set_lang(new_lang)
    return new_lang


def on_lang_change(cb):
    """Register a callback for language changes. cb(new_lang) will be called."""
    if cb not in _change_callbacks:
        _change_callbacks.append(cb)


def remove_lang_callback(cb):
    """Remove a language change callback."""
    if cb in _change_callbacks:
        _change_callbacks.remove(cb)


# ====== Layout Helpers ======

def is_rtl():
    """True if current language is RTL (Arabic)."""
    return _current_lang == "ar"


def text_anchor():
    """Tkinter anchor for text: 'e' (right) for Arabic, 'w' (left) for English."""
    return "e" if _current_lang == "ar" else "w"


def text_side():
    """Pack side for text elements: 'right' for Arabic, 'left' for English."""
    return "right" if _current_lang == "ar" else "left"


def opposite_side():
    """Opposite of text_side: 'left' for Arabic, 'right' for English."""
    return "left" if _current_lang == "ar" else "right"


def sidebar_side():
    """Side to pack sidebar: 'right' for Arabic (not used - keep left for consistency)."""
    return "left"


def content_side():
    """Side to pack content area."""
    return "left"
