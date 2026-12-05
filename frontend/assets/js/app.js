const API = "/api";
const $ = (selector) => document.querySelector(selector);
let usersCache = [];

async function request(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  if (options.body) headers["Content-Type"] = "application/json";

  const response = await fetch(API + path, {
    credentials: "same-origin",
    ...options,
    headers,
  });

  const raw = await response.text();
  let data = {};

  try {
    data = raw ? JSON.parse(raw) : {};
  } catch {
    data = { detail: raw };
  }

  if (!response.ok) {
    const detail = data.detail ?? data.message ?? "Une erreur est survenue.";
    throw new Error(formatApiError(detail));
  }

  return data;
}

function formatApiError(detail) {
  if (typeof detail === "string") return detail;

  if (Array.isArray(detail)) {
    return detail.map((item) => {
      if (typeof item === "string") return item;

      const location = Array.isArray(item.loc)
        ? item.loc.filter((part) => part !== "body").join(" → ")
        : "";
      const message = item.msg || item.message || JSON.stringify(item);

      return location ? location + " : " + message : message;
    }).join(" ; ");
  }

  if (detail && typeof detail === "object") {
    return detail.message || JSON.stringify(detail);
  }

  return "Une erreur est survenue.";
}

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  })[char]);
}

function formatDate(value) {
  return value ? new Date(value).toLocaleString("fr-FR") : "—";
}

function showMessage(element, message, success = false) {
  if (!element) return;
  element.textContent = message;
  element.classList.toggle("success", success);
}

async function logout() {
  try {
    await request("/auth/logout", { method: "POST" });
  } finally {
    window.location.href = "/login.html";
  }
}

async function currentUser() {
  try {
    const result = await request("/auth/me");
    const user = result.user;
    const expectedRole = document.body.dataset.role;

    if (expectedRole && user.role !== expectedRole) {
      const pages = {
        admin: "/admin/dashboard.html",
        it: "/it/dashboard.html",
        rh: "/rh/dashboard.html",
      };
      window.location.replace(pages[user.role] || "/login.html");
      return;
    }

    const roleLabels = {
      admin: "ADMINISTRATION",
      it: "DÉVELOPPEMENT IT",
      rh: "RESSOURCES HUMAINES",
    };
    const roleElement = $("#current-role");
    if (roleElement) roleElement.textContent = roleLabels[user.role] || user.role.toUpperCase();

    const nameElement = $("#current-user-name");
    if (nameElement) nameElement.textContent = user.nom || user.email || "Utilisateur";

    const initialsElement = $("#current-user-initials");
    if (initialsElement) {
      const displayName = (user.nom || user.email || "NX").trim();
      initialsElement.textContent = displayName
        .split(/\s+/)
        .slice(0, 2)
        .map((part) => part.charAt(0))
        .join("")
        .toUpperCase();
    }
  } catch {
    window.location.replace("/login.html");
  }
}

async function loadOverview() {
  try {
    const data = await request("/admin/overview");
    $("#active-count").textContent = data.active_sessions;
    $("#user-count").textContent = data.users;
    $("#department-count").textContent = data.departments;
    $("#login-count").textContent = data.login_events;
  } catch (error) {
    showMessage($("#overview-message"), error.message);
  }
}

function updateBulkRevokeOptions(sessionsByUser) {
  const select = $("#bulk-revoke-user");
  const button = $("#bulk-revoke-user-button");
  if (!select || !button) return;

  const previousValue = select.value;
  const eligibleUsers = [...sessionsByUser.entries()]
    .filter(([, userInfo]) => userInfo.count > 1)
    .sort((a, b) => a[1].name.localeCompare(b[1].name, "fr"));

  select.replaceChildren();
  const placeholder = document.createElement("option");
  placeholder.value = "";
  placeholder.textContent = eligibleUsers.length
    ? "Choisir un utilisateur…"
    : "Aucun utilisateur avec plusieurs sessions";
  select.append(placeholder);

  eligibleUsers.forEach(([userId, userInfo]) => {
    const option = document.createElement("option");
    option.value = userId;
    option.textContent = userInfo.name + " · " + userInfo.count + " sessions";
    option.dataset.userName = userInfo.name;
    option.dataset.sessionCount = String(userInfo.count);
    select.append(option);
  });

  select.disabled = eligibleUsers.length === 0;
  if (previousValue && eligibleUsers.some(([userId]) => userId === previousValue)) {
    select.value = previousValue;
  } else {
    select.value = "";
  }
  button.disabled = !select.value;
}

function bindBulkSessionRevoke() {
  const select = $("#bulk-revoke-user");
  const button = $("#bulk-revoke-user-button");
  if (!select || !button || button.dataset.bound === "true") return;

  button.dataset.bound = "true";
  select.addEventListener("change", () => {
    button.disabled = !select.value;
  });

  button.addEventListener("click", async () => {
    const userId = select.value;
    const option = select.selectedOptions[0];
    if (!userId || !option) return;

    const userName = option.dataset.userName || option.textContent;
    const sessionCount = Number(option.dataset.sessionCount) || 0;
    const confirmation = "Révoquer les " + sessionCount + " sessions de "
      + userName + " ? L'utilisateur sera déconnecté de tous ses appareils.";
    if (!window.confirm(confirmation)) return;

    button.disabled = true;
    select.disabled = true;
    try {
      const result = await request(
        "/sessions/user/" + encodeURIComponent(userId),
        { method: "DELETE" }
      );
      await loadSessions();
      showMessage(
        $("#sessions-message"),
        (result.revoked_count ?? sessionCount) + " session(s) de "
          + userName + " révoquée(s).",
        true
      );
    } catch (error) {
      showMessage($("#sessions-message"), error.message);
      select.disabled = false;
      button.disabled = !select.value;
    }
  });
}

async function loadSessions() {
  const body = $("#sessions-body");
  if (!body) return;
  bindBulkSessionRevoke();

  try {
    const data = await request("/sessions");
    $("#active-count").textContent = data.count;

    const sessionsByUser = new Map();
    data.sessions.forEach((session) => {
      const userId = String(session.user_id || "");
      if (!userId) return;

      const userInfo = sessionsByUser.get(userId) || {
        count: 0,
        name: session.nom || "Utilisateur",
      };
      userInfo.count += 1;
      sessionsByUser.set(userId, userInfo);
    });
    updateBulkRevokeOptions(sessionsByUser);

    body.innerHTML = data.sessions.map((session) => {
      const created = new Date(session.created_at);
      const duration = Number.isNaN(created.getTime())
        ? "—"
        : Math.max(0, Math.floor((Date.now() - created.getTime()) / 60000)) + " min";
      return "<tr>"
        + "<td>" + escapeHtml(session.nom) + "</td>"
        + "<td>" + escapeHtml(session.departement || "—") + "</td>"
        + "<td>" + escapeHtml(session.ip_address || "—") + "</td>"
        + "<td>" + formatDate(session.created_at) + "</td>"
        + "<td>" + formatDate(session.last_activity) + "</td>"
        + '<td><span class="badge">Active</span></td>'
        + "<td>" + duration + "</td>"
        + '<td><div class="session-actions">'
        + '<button class="btn btn-danger" data-revoke="' + escapeHtml(session.session_ref) + '">Révoquer</button>'
        + "</div></td>"
        + "</tr>";
    }).join("") || '<tr><td class="empty" colspan="8">Aucune session active.</td></tr>';

    body.querySelectorAll("[data-revoke]").forEach((button) => {
      button.addEventListener("click", async () => {
        if (!window.confirm("Révoquer cette session ?")) return;
        button.disabled = true;
        try {
          await request("/sessions/" + encodeURIComponent(button.dataset.revoke), { method: "DELETE" });
          await loadSessions();
        } catch (error) {
          window.alert(error.message);
          button.disabled = false;
        }
      });
    });

    filterTable("#session-search", "#sessions-body");
  } catch (error) {
    body.innerHTML = '<tr><td class="empty" colspan="8">' + escapeHtml(error.message) + "</td></tr>";
  }
}

function filterTable(inputSelector, bodySelector) {
  const input = $(inputSelector);
  const body = $(bodySelector);
  if (!input || !body) return;

  const query = input.value.toLowerCase();
  body.querySelectorAll("tr").forEach((row) => {
    row.hidden = !row.textContent.toLowerCase().includes(query);
  });
}

async function loadUsers() {
  const body = $("#users-body");
  if (!body) return;

  try {
    const [userData, departmentData] = await Promise.all([
      request("/users"),
      request("/admin/departments"),
    ]);

    usersCache = [...userData.users].sort((first, second) => {
      const firstIsAdmin = first.role === "admin" ? 0 : 1;
      const secondIsAdmin = second.role === "admin" ? 0 : 1;
      return firstIsAdmin - secondIsAdmin || first.nom.localeCompare(second.nom, "fr");
    });
    const departmentSelect = $("#user-department");
    if (departmentSelect) {
      departmentSelect.innerHTML = '<option value="">Aucun département</option>'
        + departmentData.departments
          .filter((department) => department.statut === "actif")
          .map((department) => '<option value="' + escapeHtml(department.id) + '">'
            + escapeHtml(department.nom) + "</option>")
          .join("");
    }

    body.innerHTML = usersCache.map((user) => {
      const isAdminAccount = user.role === "admin";
      const action = user.statut === "actif" ? "Désactiver" : "Réactiver";
      const actionClass = user.statut === "actif" ? "btn-light" : "btn";
      const actions = isAdminAccount
        ? '<span class="admin-account-label">Compte protégé</span>'
        : '<div class="toolbar">'
          + '<button class="btn btn-light" data-edit="' + escapeHtml(user.id) + '">Modifier</button>'
          + '<button class="btn ' + actionClass + '" data-toggle-user="' + escapeHtml(user.id) + '">'
          + action + "</button>"
          + '<button class="btn btn-danger" type="button" data-delete-user="' + escapeHtml(user.id) + '">Supprimer</button></div>';
      const departmentLabel = user.departement_nom
        ? '<span class="department-chip">' + escapeHtml(user.departement_nom) + "</span>"
        : '<span class="department-chip department-chip-empty">Non affecté</span>';
      const roleClass = isAdminAccount
        ? "badge-admin"
        : user.role === "it"
          ? "badge-role-it"
          : user.role === "rh"
            ? "badge-role-rh"
            : "badge-role";

      return "<tr" + (isAdminAccount ? ' class="admin-user-row"' : "") + ">"
        + "<td>" + escapeHtml(user.nom) + "</td>"
        + "<td>" + departmentLabel + "</td>"
        + "<td>" + escapeHtml(user.email) + "</td>"
        + '<td><span class="badge role-badge ' + roleClass + '">'
        + escapeHtml(user.role.toUpperCase()) + "</span></td>"
        + '<td><span class="badge ' + (user.statut === "actif" ? "" : "badge-off") + '">'
        + escapeHtml(user.statut) + "</span></td>"
        + "<td>" + actions + "</td>"
        + "</tr>";
    }).join("") || '<tr><td class="empty" colspan="6">Aucun utilisateur.</td></tr>';

    body.querySelectorAll("[data-edit]").forEach((button) => {
      button.addEventListener("click", () => editUser(button.dataset.edit));
    });

    body.querySelectorAll("[data-toggle-user]").forEach((button) => {
      button.addEventListener("click", () => toggleUser(button.dataset.toggleUser));
    });

    body.querySelectorAll("[data-delete-user]").forEach((button) => {
      button.addEventListener("click", () => deleteUser(button.dataset.deleteUser, button));
    });

    filterTable("#user-search", "#users-body");
  } catch (error) {
    body.innerHTML = '<tr><td class="empty" colspan="6">' + escapeHtml(error.message) + "</td></tr>";
  }
}

function resetUserForm() {
  const form = $("#user-form");
  if (!form) return;
  form.reset();
  $("#user-id").value = "";
  $("#user-password").required = true;
  $("#user-password-row").hidden = false;
  $("#user-form-title").textContent = "Créer un utilisateur";
  $("#save-user").textContent = "Créer l'utilisateur";
  showMessage($("#user-message"), "");
}

function activateUsersTab(panelId) {
  document.querySelectorAll("[data-users-tab]").forEach((button) => {
    const active = button.dataset.usersTab === panelId;
    button.classList.toggle("is-active", active);
    button.setAttribute("aria-selected", String(active));
    button.tabIndex = active ? 0 : -1;
  });

  document.querySelectorAll(".users-tab-panel").forEach((panel) => {
    panel.hidden = panel.id !== panelId;
  });
}

function editUser(userId) {
  const user = usersCache.find((item) => item.id === userId);
  if (!user) return;

  $("#user-id").value = user.id;
  $("#user-name").value = user.nom;
  $("#user-email").value = user.email;
  $("#user-role").value = user.role;
  $("#user-department").value = user.departement || "";
  $("#user-password").required = false;
  $("#user-password-row").hidden = true;
  $("#user-form-title").textContent = "Modifier un utilisateur";
  $("#save-user").textContent = "Enregistrer les modifications";
  activateUsersTab("user-form-panel");
  $("#user-form-panel").scrollIntoView({ behavior: "smooth", block: "start" });
}

async function saveUser(event) {
  event.preventDefault();
  const userId = $("#user-id").value;
  const payload = {
    nom: $("#user-name").value.trim(),
    email: $("#user-email").value.trim(),
    role: $("#user-role").value,
    departement: $("#user-department").value || null,
  };

  if (!userId) payload.password = $("#user-password").value;

  const button = $("#save-user");
  button.disabled = true;

  try {
    if (userId) {
      await request("/users/" + encodeURIComponent(userId), {
        method: "PATCH",
        body: JSON.stringify(payload),
      });
      showMessage($("#user-message"), "Utilisateur modifié.", true);
    } else {
      await request("/users", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      showMessage($("#user-message"), "Utilisateur créé.", true);
    }

    resetUserForm();
    await loadUsers();
  } catch (error) {
    showMessage($("#user-message"), error.message);
  } finally {
    button.disabled = false;
  }
}

async function toggleUser(userId) {
  const user = usersCache.find((item) => item.id === userId);
  if (!user) return;

  const nextStatus = user.statut === "actif" ? "desactive" : "actif";
  const action = nextStatus === "actif" ? "réactiver" : "désactiver";
  if (!window.confirm("Voulez-vous " + action + " ce compte ?")) return;

  try {
    await request("/users/" + encodeURIComponent(userId), {
      method: "PATCH",
      body: JSON.stringify({ statut: nextStatus }),
    });
    await loadUsers();
  } catch (error) {
    window.alert(error.message);
  }
}

async function deleteUser(userId, button) {
  const user = usersCache.find((item) => item.id === userId);
  if (!user) return;

  const confirmation = "Supprimer définitivement le compte de " + user.nom
    + " ? Ses données de compte seront retirées de MongoDB et toutes ses sessions seront révoquées. Cette action est irréversible.";
  if (!window.confirm(confirmation)) return;

  button.disabled = true;
  try {
    const result = await request("/users/" + encodeURIComponent(userId), {
      method: "DELETE",
    });
    const revokedCount = Number(result.revoked_sessions) || 0;
    showMessage(
      $("#users-message"),
      "Compte supprimé de la base de données. " + revokedCount + " session(s) révoquée(s).",
      true
    );
    await loadUsers();
  } catch (error) {
    showMessage($("#users-message"), error.message);
    button.disabled = false;
  }
}


function filterJobRows() {
  const search = ($("#jobs-search")?.value || "").trim().toLowerCase();
  const department = $("#jobs-department")?.value || "all";
  const rows = document.querySelectorAll("#jobs-body .job-row");
  let visibleCount = 0;

  rows.forEach((row) => {
    const matchesText = row.textContent.toLowerCase().includes(search);
    const matchesDepartment = department === "all" || row.dataset.department === department;
    const visible = matchesText && matchesDepartment;
    row.hidden = !visible;
    if (visible) visibleCount += 1;
  });

  const counter = $("#jobs-visible-count");
  if (counter) counter.textContent = visibleCount + " poste(s)";
}

async function saveDepartment(event) {
  event.preventDefault();

  try {
    await request("/admin/departments", {
      method: "POST",
      body: JSON.stringify({
        nom: $("#department-name").value.trim(),
        description: $("#department-description").value.trim(),
      }),
    });
    $("#department-form").reset();
    showMessage($("#department-message"), "Département créé.", true);
    await loadUsers();
  } catch (error) {
    showMessage($("#department-message"), error.message);
  }
}

async function loadLogs() {
  const body = $("#logs-body");
  if (!body) return;

  try {
    const data = await request("/admin/logs");
    body.innerHTML = data.logs.map((log) => "<tr>"
      + "<td>" + escapeHtml(log.email) + "</td>"
      + "<td>" + escapeHtml(log.ip) + "</td>"
      + "<td>" + (log.succes ? '<span class="badge">Réussie</span>' : '<span class="badge badge-off">Échouée</span>') + "</td>"
      + "<td>" + escapeHtml(log.raison) + "</td>"
      + "<td>" + formatDate(log.date) + "</td>"
      + '<td><button class="btn btn-danger" type="button" data-delete-log="' + escapeHtml(log.id) + '">Supprimer</button></td>'
      + "</tr>").join("") || '<tr><td class="empty" colspan="6">Aucun historique.</td></tr>';

    const deleteAllButton = $("#delete-all-logs");
    if (deleteAllButton) deleteAllButton.disabled = data.logs.length === 0;

    body.querySelectorAll("[data-delete-log]").forEach((button) => {
      button.addEventListener("click", () => deleteLog(button.dataset.deleteLog));
    });
  } catch (error) {
    body.innerHTML = '<tr><td class="empty" colspan="6">' + escapeHtml(error.message) + "</td></tr>";
    showMessage($("#logs-message"), error.message);
  }
}

async function deleteLog(logId) {
  if (!window.confirm("Supprimer définitivement ce log de connexion ?")) return;

  try {
    await request("/admin/logs/" + encodeURIComponent(logId), { method: "DELETE" });
    showMessage($("#logs-message"), "Log supprimé.", true);
    await loadLogs();
  } catch (error) {
    showMessage($("#logs-message"), error.message);
  }
}

async function deleteAllLogs() {
  if (!window.confirm("Supprimer définitivement tout l'historique des connexions ? Cette action est irréversible.")) return;

  const button = $("#delete-all-logs");
  if (button) button.disabled = true;

  try {
    const result = await request("/admin/logs", { method: "DELETE" });
    showMessage(
      $("#logs-message"),
      result.deleted_count + " log(s) supprimé(s).",
      true
    );
    await loadLogs();
  } catch (error) {
    showMessage($("#logs-message"), error.message);
    if (button) button.disabled = false;
  }
}

document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll("[data-logout]").forEach((button) => {
    button.addEventListener("click", logout);
  });

  const loginForm = $("#login-form");
  if (loginForm) {
    loginForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      showMessage($("#login-message"), "");

      try {
        const result = await request("/auth/login", {
          method: "POST",
          body: JSON.stringify({
            email: $("#email").value.trim(),
            password: $("#password").value,
          }),
        });
        window.location.href = result.redirect;
      } catch (error) {
        showMessage($("#login-message"), error.message);
      }
    });
  }

  if (document.body.dataset.protected === "true") currentUser();

  document.querySelectorAll("[data-users-tab]").forEach((button) => {
    button.addEventListener("click", () => activateUsersTab(button.dataset.usersTab));
  });

  if ($("#user-form")) $("#user-form").addEventListener("submit", saveUser);
  if ($("#user-cancel")) $("#user-cancel").addEventListener("click", resetUserForm);
  if ($("#department-form")) $("#department-form").addEventListener("submit", saveDepartment);
  if ($("#refresh-logs")) $("#refresh-logs").addEventListener("click", loadLogs);
  if ($("#delete-all-logs")) $("#delete-all-logs").addEventListener("click", deleteAllLogs);
  const jobsSearch = $("#jobs-search");
  const jobsDepartment = $("#jobs-department");
  if (jobsSearch) jobsSearch.addEventListener("input", filterJobRows);
  if (jobsDepartment) jobsDepartment.addEventListener("change", filterJobRows);

  if ($("#session-search")) $("#session-search").addEventListener("input", () => filterTable("#session-search", "#sessions-body"));
  if ($("#user-search")) $("#user-search").addEventListener("input", () => filterTable("#user-search", "#users-body"));
});
