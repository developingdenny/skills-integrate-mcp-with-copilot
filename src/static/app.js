document.addEventListener("DOMContentLoaded", () => {
  const AUTH_TOKEN_KEY = "mhsAuthToken";

  const activitiesList = document.getElementById("activities-list");
  const activitySelect = document.getElementById("activity");
  const signupForm = document.getElementById("signup-form");
  const signupBtn = document.getElementById("signup-btn");
  const emailInput = document.getElementById("email");
  const roleNote = document.getElementById("signup-role-note");
  const messageDiv = document.getElementById("message");

  const loginForm = document.getElementById("login-form");
  const logoutBtn = document.getElementById("logout-btn");
  const authStatus = document.getElementById("auth-status");

  let token = localStorage.getItem(AUTH_TOKEN_KEY);
  let currentUser = null;

  function showMessage(type, text) {
    messageDiv.textContent = text;
    messageDiv.className = type;
    messageDiv.classList.remove("hidden");

    setTimeout(() => {
      messageDiv.classList.add("hidden");
    }, 5000);
  }

  function clearSession() {
    token = null;
    currentUser = null;
    localStorage.removeItem(AUTH_TOKEN_KEY);
  }

  async function apiFetch(url, options = {}) {
    const headers = {
      ...(options.headers || {}),
    };

    if (token) {
      headers.Authorization = `Bearer ${token}`;
    }

    return fetch(url, {
      ...options,
      headers,
    });
  }

  function canManageEnrollment(email) {
    if (!currentUser) {
      return false;
    }

    if (currentUser.role === "admin" || currentUser.role === "staff") {
      return true;
    }

    return currentUser.role === "student" && currentUser.email === email;
  }

  function syncRoleUI() {
    if (!currentUser) {
      authStatus.textContent = "Not logged in";
      loginForm.classList.remove("hidden");
      logoutBtn.classList.add("hidden");

      signupBtn.disabled = true;
      emailInput.readOnly = false;
      emailInput.value = "";
      roleNote.textContent = "Login required to register or unregister students.";
      roleNote.className = "info";
      return;
    }

    authStatus.textContent = `Logged in as ${currentUser.username} (${currentUser.role})`;
    loginForm.classList.add("hidden");
    logoutBtn.classList.remove("hidden");

    signupBtn.disabled = false;

    if (currentUser.role === "student") {
      emailInput.value = currentUser.email;
      emailInput.readOnly = true;
      roleNote.textContent = "Student mode: you can only manage your own enrollment.";
      roleNote.className = "info";
      return;
    }

    emailInput.readOnly = false;
    roleNote.textContent = "Staff/Admin mode: you can manage any student enrollment.";
    roleNote.className = "info";
  }

  async function restoreSession() {
    if (!token) {
      syncRoleUI();
      return;
    }

    try {
      const response = await apiFetch("/auth/me");
      if (!response.ok) {
        clearSession();
        syncRoleUI();
        return;
      }

      currentUser = await response.json();
      syncRoleUI();
    } catch (error) {
      clearSession();
      syncRoleUI();
      console.error("Error restoring session:", error);
    }
  }

  async function fetchActivities() {
    try {
      const response = await fetch("/activities");
      const activities = await response.json();

      activitiesList.innerHTML = "";
      activitySelect.innerHTML = '<option value="">-- Select an activity --</option>';

      Object.entries(activities).forEach(([name, details]) => {
        const activityCard = document.createElement("div");
        activityCard.className = "activity-card";

        const spotsLeft = details.max_participants - details.participants.length;

        const participantsHTML =
          details.participants.length > 0
            ? `<div class="participants-section">
              <h5>Participants:</h5>
              <ul class="participants-list">
                ${details.participants
                  .map((email) => {
                    const deleteButton = canManageEnrollment(email)
                      ? `<button class="delete-btn" data-activity="${name}" data-email="${email}">Unregister</button>`
                      : "";
                    return `<li><span class="participant-email">${email}</span>${deleteButton}</li>`;
                  })
                  .join("")}
              </ul>
            </div>`
            : `<p><em>No participants yet</em></p>`;

        activityCard.innerHTML = `
          <h4>${name}</h4>
          <p>${details.description}</p>
          <p><strong>Schedule:</strong> ${details.schedule}</p>
          <p><strong>Availability:</strong> ${spotsLeft} spots left</p>
          <div class="participants-container">
            ${participantsHTML}
          </div>
        `;

        activitiesList.appendChild(activityCard);

        const option = document.createElement("option");
        option.value = name;
        option.textContent = name;
        activitySelect.appendChild(option);
      });

      document.querySelectorAll(".delete-btn").forEach((button) => {
        button.addEventListener("click", handleUnregister);
      });
    } catch (error) {
      activitiesList.innerHTML =
        "<p>Failed to load activities. Please try again later.</p>";
      console.error("Error fetching activities:", error);
    }
  }

  async function handleUnregister(event) {
    const button = event.target;
    const activity = button.getAttribute("data-activity");
    const email = button.getAttribute("data-email");

    try {
      const response = await apiFetch(
        `/activities/${encodeURIComponent(
          activity
        )}/unregister?email=${encodeURIComponent(email)}`,
        {
          method: "DELETE",
        }
      );

      const result = await response.json();

      if (response.ok) {
        showMessage("success", result.message);
        fetchActivities();
        return;
      }

      if (response.status === 401) {
        clearSession();
        syncRoleUI();
      }

      showMessage("error", result.detail || "An error occurred");
    } catch (error) {
      showMessage("error", "Failed to unregister. Please try again.");
      console.error("Error unregistering:", error);
    }
  }

  signupForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    const email = emailInput.value;
    const activity = activitySelect.value;

    try {
      const response = await apiFetch(
        `/activities/${encodeURIComponent(
          activity
        )}/signup?email=${encodeURIComponent(email)}`,
        {
          method: "POST",
        }
      );

      const result = await response.json();

      if (response.ok) {
        showMessage("success", result.message);
        if (currentUser?.role !== "student") {
          signupForm.reset();
        }
        fetchActivities();
        return;
      }

      if (response.status === 401) {
        clearSession();
        syncRoleUI();
      }

      showMessage("error", result.detail || "An error occurred");
    } catch (error) {
      showMessage("error", "Failed to sign up. Please try again.");
      console.error("Error signing up:", error);
    }
  });

  loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    const username = document.getElementById("username").value;
    const password = document.getElementById("password").value;

    try {
      const response = await fetch("/auth/login", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ username, password }),
      });

      const result = await response.json();

      if (!response.ok) {
        showMessage("error", result.detail || "Login failed");
        return;
      }

      token = result.token;
      currentUser = result.user;
      localStorage.setItem(AUTH_TOKEN_KEY, token);

      loginForm.reset();
      syncRoleUI();
      fetchActivities();
      showMessage("success", `Welcome ${currentUser.username}`);
    } catch (error) {
      showMessage("error", "Failed to login. Please try again.");
      console.error("Error logging in:", error);
    }
  });

  logoutBtn.addEventListener("click", async () => {
    try {
      if (token) {
        await apiFetch("/auth/logout", { method: "POST" });
      }
    } catch (error) {
      console.error("Error during logout:", error);
    }

    clearSession();
    syncRoleUI();
    fetchActivities();
    showMessage("success", "Logged out");
  });

  async function initialize() {
    await restoreSession();
    await fetchActivities();
  }

  initialize();
});
