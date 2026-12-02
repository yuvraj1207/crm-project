const TOKEN_STORAGE_KEY = "wc_crm_auth_token_v1";

const ROUTE_CONFIG = {
  "/dashboard": {
    panelId: "page-dashboard",
    title: "Dashboard / Overview",
    subtitle: "Real-time CRM summary, recent activity, and quick navigation",
    roles: ["admin", "manager", "support_agent"],
  },
  "/customers": {
    panelId: "page-customers",
    title: "Customers",
    subtitle: "Search customers, browse paginated records, and inspect order history",
    roles: ["admin", "manager", "support_agent"],
  },
  "/orders": {
    panelId: "page-orders",
    title: "Orders",
    subtitle: "Search by Order ID, filter by status, and view order status timelines",
    roles: ["admin", "manager", "support_agent"],
  },
  "/database": {
    panelId: "page-database",
    title: "Database Explorer",
    subtitle: "Inspect SQLite tables, live row counts, and paginated records",
    roles: ["admin"],
  },
  "/users": {
    panelId: "page-users",
    title: "User Management",
    subtitle: "Create accounts, assign RBAC roles, and manage active access",
    roles: ["admin"],
  },
};

const state = {
  token: localStorage.getItem(TOKEN_STORAGE_KEY) || null,
  user: null,
  activeRoute: "/dashboard",
  customers: { page: 1, limit: 10, search: "", editingId: null },
  orders: { page: 1, limit: 10, search: "", status: "all" },
  db: { activeTable: null, page: 1, limit: 10 },
};

const els = {
  loginView: document.getElementById("login-view"),
  appShell: document.getElementById("app-shell"),
  loginForm: document.getElementById("login-form"),
  loginUsername: document.getElementById("login-username"),
  loginPassword: document.getElementById("login-password"),
  loginError: document.getElementById("login-error"),
  loginSubmitBtn: document.getElementById("login-submit-btn"),

  sidebar: document.getElementById("sidebar"),
  mobileMenuBtn: document.getElementById("mobile-menu-btn"),
  sidebarUserName: document.getElementById("sidebar-user-name"),
  sidebarUserEmail: document.getElementById("sidebar-user-email"),
  sidebarUserRole: document.getElementById("sidebar-user-role"),
  logoutBtn: document.getElementById("logout-btn"),

  pageTitle: document.getElementById("page-title"),
  pageSubtitle: document.getElementById("page-subtitle"),
  healthPill: document.getElementById("health-pill"),
  refreshBtn: document.getElementById("refresh-btn"),
  forbiddenHomeBtn: document.getElementById("forbidden-home-btn"),
  toast: document.getElementById("toast"),

  cardCustomers: document.getElementById("card-customers"),
  cardOrders: document.getElementById("card-orders"),
  statCustomers: document.getElementById("stat-customers"),
  statOrders: document.getElementById("stat-orders"),
  overviewCustomers: document.getElementById("overview-customers"),
  overviewOrders: document.getElementById("overview-orders"),

  customerSearch: document.getElementById("customer-search"),
  customerPageSize: document.getElementById("customer-page-size"),
  newCustomerBtn: document.getElementById("new-customer-btn"),
  customerFormPanel: document.getElementById("customer-form-panel"),
  customerFormTitle: document.getElementById("customer-form-title"),
  customerFormCancel: document.getElementById("customer-form-cancel"),
  custFormFirst: document.getElementById("cust-form-first"),
  custFormLast: document.getElementById("cust-form-last"),
  custFormEmail: document.getElementById("cust-form-email"),
  customersTableWrap: document.getElementById("customers-table-wrap"),
  customersPagination: document.getElementById("customers-pagination"),
  customerDetailPanel: document.getElementById("customer-detail-panel"),

  orderSearch: document.getElementById("order-search"),
  orderStatusFilter: document.getElementById("order-status-filter"),
  orderPageSize: document.getElementById("order-page-size"),
  ordersTableWrap: document.getElementById("orders-table-wrap"),
  ordersPagination: document.getElementById("orders-pagination"),
  orderDetailPanel: document.getElementById("order-detail-panel"),

  dbRefreshBtn: document.getElementById("db-refresh-btn"),
  dbTablesGrid: document.getElementById("db-tables-grid"),
  dbActiveTableTitle: document.getElementById("db-active-table-title"),
  dbActiveTableMeta: document.getElementById("db-active-table-meta"),
  dbRecordsWrap: document.getElementById("db-records-wrap"),
  dbRecordsPagination: document.getElementById("db-records-pagination"),

  userCreateForm: document.getElementById("user-create-form"),
  newUserUsername: document.getElementById("new-user-username"),
  newUserRole: document.getElementById("new-user-role"),
  newUserFullname: document.getElementById("new-user-fullname"),
  newUserEmail: document.getElementById("new-user-email"),
  newUserPassword: document.getElementById("new-user-password"),
  refreshUsersBtn: document.getElementById("refresh-users-btn"),
  usersTableWrap: document.getElementById("users-table-wrap"),
};

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function formatDate(value) {
  if (!value) return "—";
  const d = new Date(value);
  return Number.isNaN(d.getTime()) ? String(value) : d.toLocaleString();
}

function statusPillClass(status) {
  switch (status) {
    case "completed":
    case "approved":
    case "processed":
    case "ping":
    case "admin":
      return "pill pill-blue";
    case "processing":
    case "pending_approval":
    case "duplicate":
    case "manager":
      return "pill pill-yellow";
    case "pending":
    case "stale":
    case "support_agent":
      return "pill pill-pink";
    case "cancelled":
    case "refunded":
    case "rejected":
    case "unauthorized":
      return "pill pill-rose";
    default:
      return "pill pill-neutral";
  }
}

let toastTimer = null;
function showToast(message, isError = false) {
  els.toast.textContent = message;
  els.toast.className = `toast show${isError ? " error" : ""}`;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => {
    els.toast.className = "toast";
  }, 3400);
}

function showLoading(container, message = "Loading...") {
  container.innerHTML = `<div class="loading-state">${escapeHtml(message)}</div>`;
}

function isAdmin() {
  return state.user?.role === "admin";
}

async function apiJson(url, options = {}) {
  const headers = {
    Accept: "application/json",
    ...(options.headers || {}),
  };
  if (state.token) {
    headers.Authorization = `Bearer ${state.token}`;
  }
  const res = await fetch(url, { ...options, headers });
  const data = await res.json().catch(() => ({}));
  if (res.status === 401 && !url.startsWith("/auth/login")) {
    clearSession();
    navigate("/login");
    throw new Error(data.detail || "Session expired. Please sign in again.");
  }
  if (!res.ok) {
    throw new Error(data.detail || `Request failed (${res.status})`);
  }
  return data;
}

/* ---------------- AUTH & ROUTING ---------------- */
function saveSession(token, user) {
  state.token = token;
  state.user = user;
  localStorage.setItem(TOKEN_STORAGE_KEY, token);
}

function clearSession() {
  state.token = null;
  state.user = null;
  localStorage.removeItem(TOKEN_STORAGE_KEY);
}

function applyRoleUI() {
  if (!state.user) return;
  els.sidebarUserName.textContent = state.user.full_name || state.user.username;
  els.sidebarUserEmail.textContent = state.user.email;
  els.sidebarUserRole.textContent = state.user.role;
  els.sidebarUserRole.className = statusPillClass(state.user.role);

  document.querySelectorAll("#sidebar-nav .nav-item").forEach((btn) => {
    const allowed = (btn.dataset.roles || "").split(",");
    btn.classList.toggle("hidden", !allowed.includes(state.user.role));
  });

  // Admin-only UI controls
  els.newCustomerBtn.classList.toggle("hidden", !isAdmin());
}

function navigate(fullPath, replace = false) {
  const url = new URL(fullPath, window.location.origin);
  const path = url.pathname === "/" ? (state.user ? "/dashboard" : "/login") : url.pathname;
  const target = `${path}${url.search}`;

  if (replace) {
    window.history.replaceState({}, "", target);
  } else if (window.location.pathname + window.location.search !== target) {
    window.history.pushState({}, "", target);
  }
  renderRoute();
}

function renderRoute() {
  const url = new URL(window.location.href);
  let path = url.pathname;
  if (path === "/") {
    path = state.user ? "/dashboard" : "/login";
    window.history.replaceState({}, "", path);
  }

  if (!state.user) {
    els.loginView.classList.remove("hidden");
    els.appShell.classList.add("hidden");
    if (path !== "/login") {
      window.history.replaceState({}, "", "/login");
    }
    return;
  }

  if (path === "/login") {
    path = "/dashboard";
    window.history.replaceState({}, "", "/dashboard");
  }

  els.loginView.classList.add("hidden");
  els.appShell.classList.remove("hidden");
  applyRoleUI();

  const cfg = ROUTE_CONFIG[path];
  document.querySelectorAll(".page-panel").forEach((p) => p.classList.remove("active"));
  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.route === path);
  });
  els.sidebar.classList.remove("open");

  if (!cfg || !cfg.roles.includes(state.user.role)) {
    state.activeRoute = path;
    els.pageTitle.textContent = "Access Denied";
    els.pageSubtitle.textContent = "You are not authorized to view this route";
    document.getElementById("page-forbidden").classList.add("active");
    return;
  }

  state.activeRoute = path;
  els.pageTitle.textContent = cfg.title;
  els.pageSubtitle.textContent = cfg.subtitle;
  document.getElementById(cfg.panelId).classList.add("active");

  if (path === "/dashboard") loadOverview();
  if (path === "/customers") loadCustomers();
  if (path === "/orders") loadOrders();
  if (path === "/database") loadDatabaseTables();
  if (path === "/users") loadUsers();
}

function renderPagination(container, meta, onPageChange) {
  if (!meta || meta.total === 0) {
    container.innerHTML = "";
    return;
  }
  const { page, limit, total, total_pages } = meta;
  const start = (page - 1) * limit + 1;
  const end = Math.min(page * limit, total);

  const pageNumbers = [];
  const windowStart = Math.max(1, page - 2);
  const windowEnd = Math.min(total_pages, page + 2);
  if (windowStart > 1) pageNumbers.push(1);
  if (windowStart > 2) pageNumbers.push("...");
  for (let p = windowStart; p <= windowEnd; p += 1) {
    pageNumbers.push(p);
  }
  if (windowEnd < total_pages - 1) pageNumbers.push("...");
  if (windowEnd < total_pages) pageNumbers.push(total_pages);

  container.innerHTML = `
    <div class="pagination-info">
      Showing ${start}–${end} of ${total} records (Page ${page} of ${total_pages})
    </div>
    <div class="pagination-controls">
      <button class="page-btn" data-page="${page - 1}" ${page <= 1 ? "disabled" : ""} type="button">Previous</button>
      ${pageNumbers
        .map((item) =>
          item === "..."
            ? `<span class="muted small">…</span>`
            : `<button class="page-btn ${item === page ? "active" : ""}" data-page="${item}" type="button">${item}</button>`
        )
        .join("")}
      <button class="page-btn" data-page="${page + 1}" ${page >= total_pages ? "disabled" : ""} type="button">Next</button>
    </div>
  `;

  container.querySelectorAll("button[data-page]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = Number(btn.dataset.page);
      if (target >= 1 && target <= total_pages && target !== page) {
        onPageChange(target);
      }
    });
  });
}

/* ---------------- HEALTH & OVERVIEW ---------------- */
async function checkHealth() {
  try {
    await fetch("/health");
    els.healthPill.textContent = "Online";
    els.healthPill.className = "pill pill-blue";
  } catch {
    els.healthPill.textContent = "Offline";
    els.healthPill.className = "pill pill-rose";
  }
}

async function loadOverview() {
  showLoading(els.overviewCustomers, "Loading recent customers...");
  showLoading(els.overviewOrders, "Loading recent orders...");

  try {
    const [custPage, ordPage] = await Promise.all([
      apiJson("/customers?page=1&limit=5"),
      apiJson("/orders?page=1&limit=5"),
    ]);

    els.statCustomers.textContent = custPage.total;
    els.statOrders.textContent = ordPage.total;

    if (custPage.items.length === 0) {
      els.overviewCustomers.innerHTML = `<div class="empty-state">No customers in database.</div>`;
    } else {
      els.overviewCustomers.innerHTML = `
        <div class="table-wrap">
          <table>
            <thead><tr><th>ID</th><th>Name</th><th>Email</th></tr></thead>
            <tbody>
              ${custPage.items
                .map(
                  (c) => `
                  <tr class="clickable-row" data-cust-id="${c.id}">
                    <td>${c.id}</td>
                    <td>${escapeHtml(`${c.first_name} ${c.last_name}`.trim() || "—")}</td>
                    <td>${escapeHtml(c.email)}</td>
                  </tr>`
                )
                .join("")}
            </tbody>
          </table>
        </div>
      `;
      els.overviewCustomers.querySelectorAll("tr[data-cust-id]").forEach((row) => {
        row.addEventListener("click", () => {
          navigate("/customers");
          openCustomerDetail(Number(row.dataset.custId));
        });
      });
    }

    if (ordPage.items.length === 0) {
      els.overviewOrders.innerHTML = `<div class="empty-state">No orders in database.</div>`;
    } else {
      els.overviewOrders.innerHTML = `
        <div class="table-wrap">
          <table>
            <thead><tr><th>Order</th><th>Customer</th><th>Status</th><th>Total</th></tr></thead>
            <tbody>
              ${ordPage.items
                .map(
                  (o) => `
                  <tr class="clickable-row" data-order-id="${o.id}">
                    <td>${o.id}</td>
                    <td>${o.customer_id}</td>
                    <td><span class="${statusPillClass(o.status)}">${escapeHtml(o.status)}</span></td>
                    <td>$${escapeHtml(o.total)}</td>
                  </tr>`
                )
                .join("")}
            </tbody>
          </table>
        </div>
      `;
      els.overviewOrders.querySelectorAll("tr[data-order-id]").forEach((row) => {
        row.addEventListener("click", () => {
          navigate("/orders");
          openOrderDetail(Number(row.dataset.orderId));
        });
      });
    }
  } catch (err) {
    showToast(err.message, true);
  }
}

/* ---------------- CUSTOMERS ---------------- */
async function loadCustomers() {
  showLoading(els.customersTableWrap, "Loading customers...");
  const params = new URLSearchParams({
    page: String(state.customers.page),
    limit: String(state.customers.limit),
  });
  if (state.customers.search.trim()) {
    params.set("search", state.customers.search.trim());
  }

  try {
    const data = await apiJson(`/customers?${params.toString()}`);

    if (data.items.length === 0) {
      els.customersTableWrap.innerHTML = `<div class="empty-state">No customers match your search criteria.</div>`;
      els.customersPagination.innerHTML = "";
      return;
    }

    els.customersTableWrap.innerHTML = `
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Name</th>
              <th>Email</th>
              <th>Last Modified</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            ${data.items
              .map(
                (c) => `
                <tr class="clickable-row" data-cust-id="${c.id}">
                  <td><strong>${c.id}</strong></td>
                  <td>${escapeHtml(`${c.first_name} ${c.last_name}`.trim() || "—")}</td>
                  <td>${escapeHtml(c.email)}</td>
                  <td>${escapeHtml(formatDate(c.date_modified))}</td>
                  <td>
                    <div class="toolbar">
                      <button class="btn btn-sm btn-blue" data-view-cust="${c.id}" type="button">Details</button>
                      ${
                        isAdmin()
                          ? `<button class="btn btn-sm btn-yellow" data-edit-cust="${c.id}" type="button">Edit</button>
                             <button class="btn btn-sm btn-rose" data-del-cust="${c.id}" type="button">Delete</button>`
                          : ""
                      }
                    </div>
                  </td>
                </tr>`
              )
              .join("")}
          </tbody>
        </table>
      </div>
    `;

    els.customersTableWrap.querySelectorAll("button[data-view-cust]").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        openCustomerDetail(Number(btn.dataset.viewCust));
      });
    });
    els.customersTableWrap.querySelectorAll("button[data-edit-cust]").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        const item = data.items.find((x) => x.id === Number(btn.dataset.editCust));
        if (item) openCustomerForm(item);
      });
    });
    els.customersTableWrap.querySelectorAll("button[data-del-cust]").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        handleDeleteCustomer(Number(btn.dataset.delCust));
      });
    });
    els.customersTableWrap.querySelectorAll("tr[data-cust-id]").forEach((row) => {
      row.addEventListener("click", () => {
        openCustomerDetail(Number(row.dataset.custId));
      });
    });

    renderPagination(els.customersPagination, data, (nextPage) => {
      state.customers.page = nextPage;
      loadCustomers();
    });
  } catch (err) {
    els.customersTableWrap.innerHTML = `<div class="empty-state">Error: ${escapeHtml(err.message)}</div>`;
    showToast(err.message, true);
  }
}

function openCustomerForm(customer = null) {
  state.customers.editingId = customer ? customer.id : null;
  els.customerFormTitle.textContent = customer ? `Edit Customer ${customer.id}` : "New Customer";
  els.custFormFirst.value = customer ? customer.first_name : "";
  els.custFormLast.value = customer ? customer.last_name : "";
  els.custFormEmail.value = customer ? customer.email : "";
  els.customerFormPanel.classList.remove("hidden");
}

async function handleCustomerFormSubmit(e) {
  e.preventDefault();
  const payload = {
    first_name: els.custFormFirst.value.trim(),
    last_name: els.custFormLast.value.trim(),
    email: els.custFormEmail.value.trim(),
  };
  try {
    if (state.customers.editingId) {
      await apiJson(`/customers/${state.customers.editingId}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      showToast(`Customer ${state.customers.editingId} updated.`);
    } else {
      const created = await apiJson("/customers", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      showToast(`Customer ${created.id} created.`);
    }
    els.customerFormPanel.classList.add("hidden");
    loadCustomers();
  } catch (err) {
    showToast(err.message, true);
  }
}

async function handleDeleteCustomer(customerId) {
  if (!window.confirm(`Delete customer ${customerId}? This action cannot be undone.`)) return;
  try {
    await apiJson(`/customers/${customerId}`, { method: "DELETE" });
    showToast(`Customer ${customerId} deleted.`);
    els.customerDetailPanel.classList.add("hidden");
    loadCustomers();
  } catch (err) {
    showToast(err.message, true);
  }
}

async function openCustomerDetail(customerId) {
  els.customerDetailPanel.classList.remove("hidden");
  showLoading(els.customerDetailPanel, `Loading customer ${customerId} details...`);

  try {
    const [customer, orders] = await Promise.all([
      apiJson(`/customers/${customerId}`),
      apiJson(`/customers/${customerId}/orders`),
    ]);

    const fullName = `${customer.first_name} ${customer.last_name}`.trim() || "Unnamed Customer";
    els.customerDetailPanel.innerHTML = `
      <div class="panel-header wrap">
        <div>
          <h3>Customer ${customer.id}: ${escapeHtml(fullName)}</h3>
          <p class="muted">${escapeHtml(customer.email)} · Modified: ${escapeHtml(formatDate(customer.date_modified))}</p>
        </div>
        <div class="toolbar">
          <button id="cust-close-detail-btn" class="btn btn-sm btn-neutral" type="button">Close</button>
        </div>
      </div>

      <h4>Order History (${orders.length})</h4>
      ${
        orders.length === 0
          ? `<div class="empty-state">This customer has no orders yet.</div>`
          : `<div class="table-wrap">
              <table>
                <thead><tr><th>Order ID</th><th>Status</th><th>Total</th><th>Modified</th><th>Timeline Steps</th></tr></thead>
                <tbody>
                  ${orders
                    .map(
                      (o) => `
                      <tr class="clickable-row" data-jump-order="${o.id}">
                        <td><strong>${o.id}</strong></td>
                        <td><span class="${statusPillClass(o.status)}">${escapeHtml(o.status)}</span></td>
                        <td>$${escapeHtml(o.total)}</td>
                        <td>${escapeHtml(formatDate(o.date_modified))}</td>
                        <td>${o.history.map((h) => escapeHtml(h.status)).join(" → ") || "—"}</td>
                      </tr>`
                    )
                    .join("")}
                </tbody>
              </table>
            </div>`
      }
    `;

    document.getElementById("cust-close-detail-btn").addEventListener("click", () => {
      els.customerDetailPanel.classList.add("hidden");
    });
    els.customerDetailPanel.querySelectorAll("tr[data-jump-order]").forEach((row) => {
      row.addEventListener("click", () => {
        navigate("/orders");
        openOrderDetail(Number(row.dataset.jumpOrder));
      });
    });
    els.customerDetailPanel.scrollIntoView({ behavior: "smooth", block: "nearest" });
  } catch (err) {
    els.customerDetailPanel.innerHTML = `<div class="empty-state">Error: ${escapeHtml(err.message)}</div>`;
    showToast(err.message, true);
  }
}

/* ---------------- ORDERS ---------------- */
async function loadOrders() {
  showLoading(els.ordersTableWrap, "Loading orders...");
  const params = new URLSearchParams({
    page: String(state.orders.page),
    limit: String(state.orders.limit),
  });
  if (state.orders.search.trim()) {
    params.set("search", state.orders.search.trim());
  }
  if (state.orders.status && state.orders.status !== "all") {
    params.set("status", state.orders.status);
  }

  try {
    const data = await apiJson(`/orders?${params.toString()}`);

    if (data.items.length === 0) {
      els.ordersTableWrap.innerHTML = `<div class="empty-state">No orders match the selected search/status filter.</div>`;
      els.ordersPagination.innerHTML = "";
      return;
    }

    els.ordersTableWrap.innerHTML = `
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Order ID</th>
              <th>Customer ID</th>
              <th>Status</th>
              <th>Total</th>
              <th>Last Modified</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            ${data.items
              .map(
                (o) => `
                <tr class="clickable-row" data-order-id="${o.id}">
                  <td><strong>${o.id}</strong></td>
                  <td>${o.customer_id}</td>
                  <td><span class="${statusPillClass(o.status)}">${escapeHtml(o.status)}</span></td>
                  <td>$${escapeHtml(o.total)}</td>
                  <td>${escapeHtml(formatDate(o.date_modified))}</td>
                  <td>
                    <button class="btn btn-sm btn-yellow" data-view-order="${o.id}" type="button">View Timeline</button>
                  </td>
                </tr>`
              )
              .join("")}
          </tbody>
        </table>
      </div>
    `;

    els.ordersTableWrap.querySelectorAll("button[data-view-order]").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        openOrderDetail(Number(btn.dataset.viewOrder));
      });
    });
    els.ordersTableWrap.querySelectorAll("tr[data-order-id]").forEach((row) => {
      row.addEventListener("click", () => {
        openOrderDetail(Number(row.dataset.orderId));
      });
    });

    renderPagination(els.ordersPagination, data, (nextPage) => {
      state.orders.page = nextPage;
      loadOrders();
    });
  } catch (err) {
    els.ordersTableWrap.innerHTML = `<div class="empty-state">Error: ${escapeHtml(err.message)}</div>`;
    showToast(err.message, true);
  }
}

async function openOrderDetail(orderId) {
  els.orderDetailPanel.classList.remove("hidden");
  showLoading(els.orderDetailPanel, `Loading order ${orderId} timeline...`);

  try {
    const order = await apiJson(`/orders/${orderId}`);
    const statuses = ["pending", "processing", "completed", "cancelled", "refunded"];
    els.orderDetailPanel.innerHTML = `
      <div class="panel-header wrap">
        <div>
          <h3>Order ${order.id}</h3>
          <p class="muted">
            Customer ${order.customer_id} · Total: <strong>$${escapeHtml(order.total)}</strong> ·
            Modified: ${escapeHtml(formatDate(order.date_modified))}
          </p>
        </div>
        <div class="toolbar">
          <span class="${statusPillClass(order.status)}">${escapeHtml(order.status)}</span>
          ${
            isAdmin()
              ? `<select id="admin-order-status-select" class="select">
                  ${statuses
                    .map(
                      (s) =>
                        `<option value="${s}" ${s === order.status ? "selected" : ""}>${s}</option>`
                    )
                    .join("")}
                 </select>
                 <button id="admin-order-status-save" class="btn btn-sm btn-blue" type="button">Update Status</button>`
              : ""
          }
          <button id="order-close-detail-btn" class="btn btn-sm btn-neutral" type="button">Close</button>
        </div>
      </div>

      <h4>Order Status Timeline</h4>
      ${
        order.history.length === 0
          ? `<div class="empty-state">No status history recorded for this order.</div>`
          : `<div class="timeline">
              ${order.history
                .map(
                  (h) => `
                  <div class="timeline-item">
                    <span class="${statusPillClass(h.status)}">${escapeHtml(h.status)}</span>
                    <span class="muted small">${escapeHtml(formatDate(h.changed_at))}</span>
                  </div>`
                )
                .join("")}
            </div>`
      }
    `;

    document.getElementById("order-close-detail-btn").addEventListener("click", () => {
      els.orderDetailPanel.classList.add("hidden");
    });

    const saveStatusBtn = document.getElementById("admin-order-status-save");
    if (saveStatusBtn) {
      saveStatusBtn.addEventListener("click", async () => {
        const newStatus = document.getElementById("admin-order-status-select").value;
        try {
          await apiJson(`/orders/${order.id}/status`, {
            method: "PATCH",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ status: newStatus }),
          });
          showToast(`Order ${order.id} status updated to ${newStatus}.`);
          openOrderDetail(order.id);
          loadOrders();
        } catch (err) {
          showToast(err.message, true);
        }
      });
    }

    els.orderDetailPanel.scrollIntoView({ behavior: "smooth", block: "nearest" });
  } catch (err) {
    els.orderDetailPanel.innerHTML = `<div class="empty-state">Error: ${escapeHtml(err.message)}</div>`;
    showToast(err.message, true);
  }
}

/* ---------------- DATABASE EXPLORER ---------------- */
async function loadDatabaseTables() {
  showLoading(els.dbTablesGrid, "Loading database tables...");
  try {
    const data = await apiJson("/database/tables");

    els.dbTablesGrid.innerHTML = data.tables
      .map(
        (t) => `
        <button class="db-table-card ${state.db.activeTable === t.name ? "active" : ""}" data-table="${escapeHtml(t.name)}" type="button">
          <span class="db-table-name">${escapeHtml(t.name)}</span>
          <span class="db-table-count">${t.row_count}</span>
          <span class="muted small">${t.columns.length} columns</span>
        </button>`
      )
      .join("");

    els.dbTablesGrid.querySelectorAll("button[data-table]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.db.activeTable = btn.dataset.table;
        state.db.page = 1;
        loadDatabaseTables();
        loadTableRecords();
      });
    });

    if (state.db.activeTable) {
      loadTableRecords();
    }
  } catch (err) {
    els.dbTablesGrid.innerHTML = `<div class="empty-state">Error: ${escapeHtml(err.message)}</div>`;
    showToast(err.message, true);
  }
}

async function loadTableRecords() {
  const tableName = state.db.activeTable;
  if (!tableName) return;

  els.dbActiveTableTitle.textContent = `Table: ${tableName}`;
  els.dbActiveTableMeta.textContent = "Live SQLite records (newest first)";
  showLoading(els.dbRecordsWrap, `Loading records from ${tableName}...`);

  try {
    const data = await apiJson(
      `/database/tables/${encodeURIComponent(tableName)}?page=${state.db.page}&limit=${state.db.limit}`
    );

    if (data.items.length === 0) {
      els.dbRecordsWrap.className = "";
      els.dbRecordsWrap.innerHTML = `<div class="empty-state">Table '${escapeHtml(tableName)}' is currently empty.</div>`;
      els.dbRecordsPagination.innerHTML = "";
      return;
    }

    els.dbRecordsWrap.className = "";
    els.dbRecordsWrap.innerHTML = `
      <div class="table-wrap">
        <table>
          <thead>
            <tr>${data.columns.map((c) => `<th>${escapeHtml(c)}</th>`).join("")}</tr>
          </thead>
          <tbody>
            ${data.items
              .map(
                (row) => `
                <tr>
                  ${data.columns.map((c) => `<td class="small">${escapeHtml(row[c] ?? "—")}</td>`).join("")}
                </tr>`
              )
              .join("")}
          </tbody>
        </table>
      </div>
    `;

    renderPagination(els.dbRecordsPagination, data, (nextPage) => {
      state.db.page = nextPage;
      loadTableRecords();
    });
  } catch (err) {
    els.dbRecordsWrap.innerHTML = `<div class="empty-state">Error: ${escapeHtml(err.message)}</div>`;
    showToast(err.message, true);
  }
}

/* ---------------- USER MANAGEMENT (ADMIN) ---------------- */
async function loadUsers() {
  showLoading(els.usersTableWrap, "Loading users...");
  try {
    const users = await apiJson("/users");
    els.usersTableWrap.innerHTML = `
      <div class="table-wrap">
        <table>
          <thead><tr><th>ID</th><th>Username</th><th>Email</th><th>Role</th><th>Status</th><th>Actions</th></tr></thead>
          <tbody>
            ${users
              .map(
                (u) => `
                <tr>
                  <td>${u.id}</td>
                  <td><strong>${escapeHtml(u.username)}</strong><div class="muted small">${escapeHtml(u.full_name)}</div></td>
                  <td>${escapeHtml(u.email)}</td>
                  <td>
                    <select class="select" data-user-role="${u.id}" ${u.id === state.user.id ? "disabled" : ""}>
                      <option value="admin" ${u.role === "admin" ? "selected" : ""}>admin</option>
                      <option value="manager" ${u.role === "manager" ? "selected" : ""}>manager</option>
                      <option value="support_agent" ${u.role === "support_agent" ? "selected" : ""}>support_agent</option>
                    </select>
                  </td>
                  <td><span class="pill ${u.is_active ? "pill-blue" : "pill-rose"}">${u.is_active ? "Active" : "Disabled"}</span></td>
                  <td>
                    <div class="toolbar">
                      <button class="btn btn-sm btn-yellow" data-toggle-user="${u.id}" data-active="${u.is_active}" ${u.id === state.user.id ? "disabled" : ""} type="button">
                        ${u.is_active ? "Disable" : "Enable"}
                      </button>
                      <button class="btn btn-sm btn-rose" data-del-user="${u.id}" ${u.id === state.user.id ? "disabled" : ""} type="button">Delete</button>
                    </div>
                  </td>
                </tr>`
              )
              .join("")}
          </tbody>
        </table>
      </div>
    `;

    els.usersTableWrap.querySelectorAll("select[data-user-role]").forEach((sel) => {
      sel.addEventListener("change", async () => {
        const userId = Number(sel.dataset.userRole);
        try {
          await apiJson(`/users/${userId}`, {
            method: "PATCH",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ role: sel.value }),
          });
          showToast(`Updated role for user ${userId} to ${sel.value}.`);
          loadUsers();
        } catch (err) {
          showToast(err.message, true);
          loadUsers();
        }
      });
    });

    els.usersTableWrap.querySelectorAll("button[data-toggle-user]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const userId = Number(btn.dataset.toggleUser);
        const currentlyActive = btn.dataset.active === "true";
        try {
          await apiJson(`/users/${userId}`, {
            method: "PATCH",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ is_active: !currentlyActive }),
          });
          showToast(`User ${userId} ${currentlyActive ? "disabled" : "enabled"}.`);
          loadUsers();
        } catch (err) {
          showToast(err.message, true);
        }
      });
    });

    els.usersTableWrap.querySelectorAll("button[data-del-user]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const userId = Number(btn.dataset.delUser);
        if (!window.confirm(`Delete user ${userId}?`)) return;
        try {
          await apiJson(`/users/${userId}`, { method: "DELETE" });
          showToast(`User ${userId} deleted.`);
          loadUsers();
        } catch (err) {
          showToast(err.message, true);
        }
      });
    });
  } catch (err) {
    els.usersTableWrap.innerHTML = `<div class="empty-state">Error: ${escapeHtml(err.message)}</div>`;
    showToast(err.message, true);
  }
}

async function handleCreateUser(e) {
  e.preventDefault();
  try {
    const created = await apiJson("/users", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        username: els.newUserUsername.value.trim(),
        role: els.newUserRole.value,
        full_name: els.newUserFullname.value.trim(),
        email: els.newUserEmail.value.trim(),
        password: els.newUserPassword.value,
      }),
    });
    els.userCreateForm.reset();
    showToast(`Created user '${created.username}' (${created.role}).`);
    loadUsers();
  } catch (err) {
    showToast(err.message, true);
  }
}

/* ---------------- EVENT BINDINGS ---------------- */
function debounce(fn, delay = 260) {
  let timer = null;
  return (...args) => {
    clearTimeout(timer);
    timer = setTimeout(() => fn(...args), delay);
  };
}

function initEvents() {
  window.addEventListener("popstate", renderRoute);

  els.loginForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    els.loginError.classList.add("hidden");
    els.loginSubmitBtn.disabled = true;
    els.loginSubmitBtn.textContent = "Signing in...";

    try {
      const data = await apiJson("/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          username: els.loginUsername.value.trim(),
          password: els.loginPassword.value,
        }),
      });
      saveSession(data.access_token, data.user);
      els.loginPassword.value = "";
      navigate("/dashboard", true);
      showToast(`Welcome, ${data.user.full_name || data.user.username}!`);
    } catch (err) {
      els.loginError.textContent = err.message;
      els.loginError.classList.remove("hidden");
    } finally {
      els.loginSubmitBtn.disabled = false;
      els.loginSubmitBtn.textContent = "Sign In";
    }
  });

  els.logoutBtn.addEventListener("click", async () => {
    try {
      await fetch("/auth/logout", { method: "POST" });
    } catch {
      // Ignore network errors on logout
    }
    clearSession();
    navigate("/login", true);
    showToast("Logged out.");
  });

  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.addEventListener("click", () => navigate(btn.dataset.route));
  });

  document.querySelectorAll("[data-nav]").forEach((btn) => {
    btn.addEventListener("click", () => navigate(btn.dataset.nav));
  });

  els.forbiddenHomeBtn.addEventListener("click", () => navigate("/dashboard"));

  // Clickable dashboard cards
  els.cardCustomers.addEventListener("click", () => navigate("/customers"));
  els.cardOrders.addEventListener("click", () => navigate("/orders"));

  els.mobileMenuBtn.addEventListener("click", () => {
    els.sidebar.classList.toggle("open");
  });

  els.refreshBtn.addEventListener("click", () => {
    checkHealth();
    renderRoute();
    showToast("Refreshed active view.");
  });

  els.newCustomerBtn.addEventListener("click", () => openCustomerForm(null));
  els.customerFormCancel.addEventListener("click", () => {
    els.customerFormPanel.classList.add("hidden");
  });
  els.customerFormPanel.addEventListener("submit", handleCustomerFormSubmit);

  els.customerSearch.addEventListener(
    "input",
    debounce(() => {
      state.customers.search = els.customerSearch.value;
      state.customers.page = 1;
      loadCustomers();
    })
  );
  els.customerPageSize.addEventListener("change", () => {
    state.customers.limit = Number(els.customerPageSize.value);
    state.customers.page = 1;
    loadCustomers();
  });

  els.orderSearch.addEventListener(
    "input",
    debounce(() => {
      state.orders.search = els.orderSearch.value;
      state.orders.page = 1;
      loadOrders();
    })
  );
  els.orderStatusFilter.addEventListener("change", () => {
    state.orders.status = els.orderStatusFilter.value;
    state.orders.page = 1;
    loadOrders();
  });
  els.orderPageSize.addEventListener("change", () => {
    state.orders.limit = Number(els.orderPageSize.value);
    state.orders.page = 1;
    loadOrders();
  });

  els.dbRefreshBtn.addEventListener("click", loadDatabaseTables);

  els.userCreateForm.addEventListener("submit", handleCreateUser);
  els.refreshUsersBtn.addEventListener("click", loadUsers);
}

async function bootstrap() {
  initEvents();
  await checkHealth();

  if (state.token) {
    try {
      state.user = await apiJson("/auth/me");
    } catch {
      clearSession();
    }
  }
  renderRoute();
}

bootstrap();
