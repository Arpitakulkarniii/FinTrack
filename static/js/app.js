(function () {
  "use strict";

  const API = "/api/v1";
  const TOKEN_KEY = "fintrack_access_token";

  const fmtMoney = new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });

  let currentUser = null;
  let recordsPage = 1;
  let auditPage = 1;
  let recordFilters = {};
  let chartMonthly = null;
  let chartWeekly = null;

  function $(sel, root) {
    return (root || document).querySelector(sel);
  }
  function $all(sel, root) {
    return Array.from((root || document).querySelectorAll(sel));
  }

  function toast(msg, isError) {
    const el = $("#toast");
    el.textContent = msg;
    el.classList.toggle("error", !!isError);
    el.hidden = false;
    clearTimeout(el._t);
    el._t = setTimeout(function () {
      el.hidden = true;
    }, 4200);
  }

  function parseErrorDetail(detail) {
    if (detail == null) return "Request failed";
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) {
      return detail
        .map(function (d) {
          return d.msg || JSON.stringify(d);
        })
        .join("; ");
    }
    return String(detail);
  }

  async function api(path, opts) {
    opts = opts || {};
    const headers = { Accept: "application/json" };
    if (opts.body && !(opts.body instanceof FormData)) {
      headers["Content-Type"] = "application/json";
    }
    if (!opts.skipAuth) {
      const t = localStorage.getItem(TOKEN_KEY);
      if (t) headers["Authorization"] = "Bearer " + t;
    }
    const res = await fetch(API + path, {
      method: opts.method || "GET",
      headers: headers,
      body: opts.body && !(opts.body instanceof FormData) ? JSON.stringify(opts.body) : opts.body,
    });
    if (res.status === 204) return null;
    const text = await res.text();
    let data = null;
    try {
      data = text ? JSON.parse(text) : null;
    } catch (_) {
      data = { detail: text || res.statusText };
    }
    if (!res.ok) {
      throw new Error(parseErrorDetail(data && data.detail));
    }
    return data;
  }

  function getToken() {
    return localStorage.getItem(TOKEN_KEY);
  }

  function showAuth() {
    $("#view-auth").hidden = false;
    $("#view-app").hidden = true;
  }

  function showApp() {
    $("#view-auth").hidden = true;
    $("#view-app").hidden = false;
  }

  function applyRoleUI(role) {
    const isAdmin = role === "admin";
    const isAnalyst = role === "analyst" || isAdmin;
    const isViewer = role === "viewer";

    $all(".admin-only").forEach(function (el) {
      el.hidden = !isAdmin;
    });
    $all(".analyst-only").forEach(function (el) {
      el.hidden = !isAnalyst;
    });

    $("#viewer-note").hidden = !isViewer;
    $("#analytics-block").hidden = isViewer;
  }

  async function loadMe() {
    currentUser = await api("/auth/me");
    $("#user-email").textContent = currentUser.email;
    $("#user-role-pill").textContent = currentUser.role;
    applyRoleUI(currentUser.role);
    return currentUser;
  }

  function renderSummary(s) {
    $("#sum-income").textContent = fmtMoney.format(Number(s.total_income));
    $("#sum-expense").textContent = fmtMoney.format(Number(s.total_expense));
    $("#sum-net").textContent = fmtMoney.format(Number(s.net_balance));
  }

  async function loadSummary() {
    const s = await api("/dashboard/summary");
    renderSummary(s);
  }

  function destroyCharts() {
    if (chartMonthly) {
      chartMonthly.destroy();
      chartMonthly = null;
    }
    if (chartWeekly) {
      chartWeekly.destroy();
      chartWeekly = null;
    }
  }

  function buildLineChart(canvasId, points, label) {
    const ctx = document.getElementById(canvasId);
    if (!ctx || typeof Chart === "undefined") return null;
    const labels = points.map(function (p) {
      return String(p.period_start);
    });
    return new Chart(ctx, {
      type: "line",
      data: {
        labels: labels,
        datasets: [
          {
            label: "Income",
            data: points.map(function (p) {
              return Number(p.total_income);
            }),
            borderColor: "#34d399",
            backgroundColor: "rgba(52, 211, 153, 0.1)",
            tension: 0.25,
            fill: true,
          },
          {
            label: "Expense",
            data: points.map(function (p) {
              return Number(p.total_expense);
            }),
            borderColor: "#f87171",
            backgroundColor: "rgba(248, 113, 113, 0.08)",
            tension: 0.25,
            fill: true,
          },
        ],
      },
      options: {
        responsive: true,
        plugins: { legend: { labels: { color: "#8b9cb3" } } },
        scales: {
          x: { ticks: { color: "#8b9cb3", maxRotation: 45 }, grid: { color: "#2e3a4d" } },
          y: { ticks: { color: "#8b9cb3" }, grid: { color: "#2e3a4d" } },
        },
      },
    });
  }

  async function loadAnalytics() {
    if (!currentUser || currentUser.role === "viewer") return;
    destroyCharts();
    const data = await api("/dashboard/analytics");
    renderSummary(data.summary);

    chartMonthly = buildLineChart("chart-monthly", data.monthly_trends || [], "Monthly");
    chartWeekly = buildLineChart("chart-weekly", data.weekly_trends || [], "Weekly");

    const catBody = $("#category-tbody");
    catBody.textContent = "";
    (data.category_breakdown || []).forEach(function (row) {
      const tr = document.createElement("tr");
      [["category"], ["total_income"], ["total_expense"], ["net"]].forEach(function (keys, i) {
        const td = document.createElement("td");
        const key = keys[0];
        const val = row[key];
        td.textContent =
          i === 0 ? String(val) : fmtMoney.format(Number(val));
        tr.appendChild(td);
      });
      catBody.appendChild(tr);
    });

    const recBody = $("#recent-tbody");
    recBody.textContent = "";
    (data.recent_activity || []).forEach(function (r) {
      const tr = document.createElement("tr");
      [
        String(r.record_date),
        r.type,
        r.category,
        fmtMoney.format(Number(r.amount)),
        r.notes ? String(r.notes).slice(0, 80) + (String(r.notes).length > 80 ? "…" : "") : "—",
      ].forEach(function (text, idx) {
        const td = document.createElement("td");
        td.textContent = text;
        if (idx === 1) {
          td.className = r.type === "income" ? "type-income" : "type-expense";
        }
        tr.appendChild(td);
      });
      recBody.appendChild(tr);
    });
  }

  let recordsMeta = { page: 1, page_size: 20, total: 0, pages: 0 };

  function buildQuery(params) {
    const q = new URLSearchParams();
    Object.keys(params).forEach(function (k) {
      const v = params[k];
      if (v !== undefined && v !== null && v !== "") q.set(k, v);
    });
    const s = q.toString();
    return s ? "?" + s : "";
  }

  async function loadRecords() {
    if (!currentUser || currentUser.role === "viewer") return;
    const params = Object.assign({ page: recordsPage, page_size: 20 }, recordFilters);
    const data = await api("/records" + buildQuery(params));
    recordsMeta = data.meta;
    $("#records-meta").textContent =
      "Page " + data.meta.page + " of " + (data.meta.pages || 1) + " · " + data.meta.total + " records";
    $("#records-prev").disabled = data.meta.page <= 1;
    $("#records-next").disabled = data.meta.page >= (data.meta.pages || 1);

    const tbody = $("#records-tbody");
    tbody.textContent = "";
    const isAdmin = currentUser.role === "admin";

    (data.items || []).forEach(function (r) {
      const tr = document.createElement("tr");
      const cells = [
        String(r.record_date),
        r.type,
        r.category,
        fmtMoney.format(Number(r.amount)),
        r.notes ? String(r.notes).slice(0, 60) + (String(r.notes).length > 60 ? "…" : "") : "—",
      ];
      cells.forEach(function (text, idx) {
        const td = document.createElement("td");
        td.textContent = text;
        if (idx === 1) td.className = r.type === "income" ? "type-income" : "type-expense";
        tr.appendChild(td);
      });

      if (isAdmin) {
        const td = document.createElement("td");
        td.className = "row-actions";
        const bEdit = document.createElement("button");
        bEdit.type = "button";
        bEdit.className = "btn ghost";
        bEdit.textContent = "Edit";
        bEdit.addEventListener("click", function () {
          openRecordModal(r);
        });
        const bDel = document.createElement("button");
        bDel.type = "button";
        bDel.className = "btn ghost";
        bDel.textContent = "Delete";
        bDel.addEventListener("click", function () {
          if (confirm("Soft-delete this record?")) deleteRecord(r.id);
        });
        td.appendChild(bEdit);
        td.appendChild(bDel);
        tr.appendChild(td);
      }
      tbody.appendChild(tr);
    });
  }

  async function deleteRecord(id) {
    try {
      await api("/records/" + id, { method: "DELETE" });
      toast("Record removed");
      await loadRecords();
      await loadSummary();
      if (currentUser.role !== "viewer") await loadAnalytics();
    } catch (e) {
      toast(e.message, true);
    }
  }

  function openRecordModal(record) {
    const form = $("#form-record");
    const modal = $("#modal-record");
    if (record) {
      $("#modal-record-title").textContent = "Edit record";
      form.id.value = record.id;
      form.amount.value = record.amount;
      form.type.value = record.type;
      form.category.value = record.category;
      form.record_date.value = String(record.record_date).slice(0, 10);
      form.notes.value = record.notes || "";
    } else {
      $("#modal-record-title").textContent = "New record";
      form.reset();
      form.id.value = "";
      form.record_date.value = new Date().toISOString().slice(0, 10);
    }
    modal.hidden = false;
  }

  function closeModal(id) {
    $("#" + id).hidden = true;
  }

  async function loadUsers() {
    const users = await api("/users");
    const tbody = $("#users-tbody");
    tbody.textContent = "";
    users.forEach(function (u) {
      const tr = document.createElement("tr");
      [u.email, u.full_name, u.role, u.is_active ? "Yes" : "No"].forEach(function (text) {
        const td = document.createElement("td");
        td.textContent = text;
        tr.appendChild(td);
      });
      const td = document.createElement("td");
      td.className = "row-actions";
      const b = document.createElement("button");
      b.type = "button";
      b.className = "btn ghost";
      b.textContent = "Edit";
      b.addEventListener("click", function () {
        openUserModal(u);
      });
      td.appendChild(b);
      tr.appendChild(td);
      tbody.appendChild(tr);
    });
  }

  function openUserModal(user) {
    const modal = $("#modal-user");
    const form = $("#form-user");
    $all(".new-only", modal).forEach(function (el) {
      el.style.display = user ? "none" : "";
    });
    $all(".edit-only", modal).forEach(function (el) {
      el.hidden = !user;
    });
    if (user) {
      $("#modal-user-title").textContent = "Edit user";
      form.id.value = user.id;
      form.role.value = user.role;
      form.querySelector('[name="is_active"]').checked = user.is_active;
    } else {
      $("#modal-user-title").textContent = "New user";
      form.reset();
      form.id.value = "";
    }
    modal.hidden = false;
  }

  let auditMeta = { page: 1, page_size: 50, total: 0, pages: 0 };

  async function loadAudit() {
    const data = await api("/audit-logs" + buildQuery({ page: auditPage, page_size: 50 }));
    auditMeta = data.meta;
    $("#audit-meta").textContent =
      "Page " + data.meta.page + " of " + (data.meta.pages || 1) + " · " + data.meta.total + " entries";
    $("#audit-prev").disabled = data.meta.page <= 1;
    $("#audit-next").disabled = data.meta.page >= (data.meta.pages || 1);

    const tbody = $("#audit-tbody");
    tbody.textContent = "";
    (data.items || []).forEach(function (a) {
      const tr = document.createElement("tr");
      const det = a.details ? JSON.stringify(a.details) : "—";
      [
        new Date(a.created_at).toLocaleString(),
        a.action,
        a.entity_type,
        a.entity_id || "—",
        det.length > 120 ? det.slice(0, 120) + "…" : det,
      ].forEach(function (text) {
        const td = document.createElement("td");
        td.textContent = text;
        tr.appendChild(td);
      });
      tbody.appendChild(tr);
    });
  }

  async function initApp() {
    try {
      await loadMe();
        await Promise.all([
            loadSummary(),
            currentUser.role !== "viewer" ? loadAnalytics() : Promise.resolve()
        ]);
    } catch (e) {
      localStorage.removeItem(TOKEN_KEY);
      showAuth();
      toast(e.message || "Session expired", true);
      return;
    }
    activatePanel("panel-dashboard");
  }

  function activatePanel(panelId) {
    $all(".panel-page").forEach(function (p) {
      p.classList.toggle("active", p.id === panelId);
    });
    $all(".subtab").forEach(function (t) {
      t.classList.toggle("active", t.getAttribute("data-panel") === panelId);
    });

    if (panelId === "panel-records" && currentUser && currentUser.role !== "viewer") {
      recordsPage = 1;
      loadRecords().catch(function (e) {
        toast(e.message, true);
      });
    }
    if (panelId === "panel-users") {
      loadUsers().catch(function (e) {
        toast(e.message, true);
      });
    }
    if (panelId === "panel-audit") {
      auditPage = 1;
      loadAudit().catch(function (e) {
        toast(e.message, true);
      });
    }
  }

  /* Tabs auth */
  $all(".tabs .tab").forEach(function (tab) {
    tab.addEventListener("click", function () {
      const name = tab.getAttribute("data-tab");
      $all(".tabs .tab").forEach(function (t) {
        t.classList.toggle("active", t === tab);
      });
      $all("#form-login, #form-register").forEach(function (f) {
        f.classList.remove("active");
      });
      if (name === "login") $("#form-login").classList.add("active");
      else $("#form-register").classList.add("active");
    });
  });

  $("#form-login").addEventListener("submit", async function (ev) {
    ev.preventDefault();
    const fd = new FormData(ev.target);
    try {
      const data = await api(
        "/auth/login",
        {
          method: "POST",
          body: { email: fd.get("email"), password: fd.get("password") },
          skipAuth: true,
        }
      );
      localStorage.setItem(TOKEN_KEY, data.access_token);
      showApp();
      await initApp();
      toast("Signed in");
    } catch (e) {
      toast(e.message, true);
    }
  });

  $("#form-register").addEventListener("submit", async function (ev) {
    ev.preventDefault();
    const fd = new FormData(ev.target);
    try {
      await api(
        "/auth/register",
        {
          method: "POST",
          body: {
            email: fd.get("email"),
            password: fd.get("password"),
            full_name: fd.get("full_name"),
          },
          skipAuth: true,
        }
      );
      toast("Account created. Sign in with your email.");
      $all(".tabs .tab")[0].click();
      ev.target.reset();
    } catch (e) {
      toast(e.message, true);
    }
  });

  $("#btn-logout").addEventListener("click", function () {
    localStorage.removeItem(TOKEN_KEY);
    currentUser = null;
    destroyCharts();
    showAuth();
    toast("Logged out");
  });

  $("#subnav").addEventListener("click", function (ev) {
    const btn = ev.target.closest(".subtab");
    if (!btn) return;
    const panel = btn.getAttribute("data-panel");
    if (panel) activatePanel(panel);
  });

  $("#form-record-filters").addEventListener("submit", function (ev) {
    ev.preventDefault();
    const fd = new FormData(ev.target);
    recordFilters = {
      date_from: fd.get("date_from") || undefined,
      date_to: fd.get("date_to") || undefined,
      category: fd.get("category") || undefined,
      type: fd.get("type") || undefined,
    };
    recordsPage = 1;
    loadRecords().catch(function (e) {
      toast(e.message, true);
    });
  });

  $("#records-prev").addEventListener("click", function () {
    if (recordsPage > 1) {
      recordsPage--;
      loadRecords().catch(function (e) {
        toast(e.message, true);
      });
    }
  });
  $("#records-next").addEventListener("click", function () {
    if (recordsPage < (recordsMeta.pages || 1)) {
      recordsPage++;
      loadRecords().catch(function (e) {
        toast(e.message, true);
      });
    }
  });

  $("#audit-prev").addEventListener("click", function () {
    if (auditPage > 1) {
      auditPage--;
      loadAudit().catch(function (e) {
        toast(e.message, true);
      });
    }
  });
  $("#audit-next").addEventListener("click", function () {
    if (auditPage < (auditMeta.pages || 1)) {
      auditPage++;
      loadAudit().catch(function (e) {
        toast(e.message, true);
      });
    }
  });

  $("#btn-new-record").addEventListener("click", function () {
    openRecordModal(null);
  });

  $("#form-record").addEventListener("submit", async function (ev) {
    ev.preventDefault();
    const fd = new FormData(ev.target);
    const id = fd.get("id");
    const body = {
      amount: Number(fd.get("amount")),
      type: fd.get("type"),
      category: fd.get("category"),
      record_date: fd.get("record_date"),
      notes: fd.get("notes") || null,
    };
    try {
      if (id) {
        await api("/records/" + id, { method: "PATCH", body: body });
        toast("Record updated");
      } else {
        await api("/records", { method: "POST", body: body });
        toast("Record created");
      }
      closeModal("modal-record");
      await loadRecords();
      await loadSummary();
      await loadAnalytics();
    } catch (e) {
      toast(e.message, true);
    }
  });

  $("#btn-new-user").addEventListener("click", function () {
    openUserModal(null);
  });

  $("#form-user").addEventListener("submit", async function (ev) {
    ev.preventDefault();
    const fd = new FormData(ev.target);
    const id = fd.get("id");
    try {
      if (id) {
        await api("/users/" + id, {
          method: "PATCH",
          body: {
            role: fd.get("role"),
            is_active: ev.target.querySelector('[name="is_active"]').checked,
          },
        });
        toast("User updated");
      } else {
        const email = fd.get("email");
        const password = fd.get("password");
        const full_name = fd.get("full_name");
        if (!email || !password || !full_name) {
          toast("Email, password, and full name are required", true);
          return;
        }
        await api("/users", {
          method: "POST",
          body: {
            email: email,
            password: password,
            full_name: full_name,
            role: fd.get("role"),
          },
        });
        toast("User created");
      }
      closeModal("modal-user");
      await loadUsers();
    } catch (e) {
      toast(e.message, true);
    }
  });

  document.body.addEventListener("click", function (ev) {
    const cl = ev.target.getAttribute && ev.target.getAttribute("data-close");
    if (cl) closeModal(cl);
  });

  /* Boot */
  if (getToken()) {
    showApp();
    initApp();
  } else {
    showAuth();
  }
})();
