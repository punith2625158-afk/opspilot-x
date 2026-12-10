"use strict";

const $ = (id) => document.getElementById(id);
const token = $("token");
const rows = $("rows");
const statusLabels = {open: "Open", recovery_simulated: "Recovery simulated"};
let busy = false;

async function api(path, body) {
  const headers = {Authorization: "Bearer " + token.value};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const response = await fetch("/api/" + path, {
    method: body === undefined ? "GET" : "POST",
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
    signal: AbortSignal.timeout(10000),
  });
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = typeof data?.detail === "string" ? data.detail : "Request failed (HTTP " + response.status + ").";
    throw Object.assign(new Error(detail), {status: response.status});
  }
  if (data === null) throw new Error("The server returned an unreadable response.");
  return data;
}

function notice(message, error = false) {
  $("notice").textContent = message;
  $("notice").toggleAttribute("data-error", error);
}

function show(data) {
  $("output").textContent = typeof data === "string" ? data : JSON.stringify(data, null, 2);
}

function setBusy(value) {
  busy = value;
  for (const control of document.querySelectorAll("#telemetry input, #telemetry button, #refresh, #rows button")) {
    control.disabled = value;
  }
}

async function run(task) {
  if (busy) return;
  if (!token.value) {
    notice("Enter your operator token first.", true);
    token.focus();
    return;
  }
  setBusy(true);
  try {
    await task();
  } catch (error) {
    if (error.status === 401) {
      rows.replaceChildren();
      show("Select an incident.");
    }
    notice(error.name === "TimeoutError" ? "Request timed out. Refresh before retrying." : error.message, true);
  } finally {
    setBusy(false);
  }
}

function cell(text) {
  const node = document.createElement("td");
  node.textContent = text;
  return node;
}

function action(label, fn) {
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = label;
  button.onclick = fn;
  button.disabled = busy;
  return button;
}

function render(incidents) {
  rows.replaceChildren();
  for (const incident of incidents) {
    const row = document.createElement("tr");
    row.append(cell(incident.service), cell(incident.latency + " ms"),
      cell((incident.errors * 100).toFixed(1) + "%"), cell(statusLabels[incident.status] ?? incident.status));
    const actions = cell("");
    const path = "incidents/" + encodeURIComponent(incident.id);
    actions.append(action("Investigate", () => run(async () => {
      show(await api(path + "/diagnosis"));
      notice("Diagnosis loaded. The suggested cause is not confirmed.");
    })));
    if (incident.status === "open") {
      const simulate = action("Simulate", () => {
        if (busy || !confirm("Approve sandbox simulation? No real infrastructure will change.")) return;
        return run(async () => {
          const result = await api(path + "/simulate", {
            key: crypto.randomUUID(), approved: true,
          });
          show(result);
          row.cells[3].textContent = "Recovery simulated";
          simulate.remove();
          try {
            await refresh();
            notice("Recovery simulated. No real infrastructure changed.");
          } catch {
            notice("Recovery was recorded, but the queue could not refresh. Use Refresh to retry.", true);
          }
        });
      });
      actions.append(simulate);
    }
    row.append(actions);
    rows.append(row);
  }
}

async function refresh() {
  const incidents = await api("incidents");
  render(incidents);
  return incidents.length;
}

function loadQueue() {
  return run(async () => {
    const count = await refresh();
    notice(count ? "Incident queue updated." : "No incidents yet. Submit synthetic telemetry to get started.");
  });
}

$("refresh").onclick = loadQueue;
token.addEventListener("input", () => {
  rows.replaceChildren();
  show("Select an incident.");
  notice("Use Refresh to load incidents with this token.");
});
$("telemetry").addEventListener("submit", (event) => {
  event.preventDefault();
  if (!$("telemetry").reportValidity()) return;
  return run(async () => {
    const result = await api("telemetry", {
      service: $("service").value,
      latency: $("latency").valueAsNumber,
      errors: $("errors").valueAsNumber,
    });
    show(result);
    await refresh();
    notice(result.incident ? "Incident recorded in the queue." : "Telemetry recorded. No incident detected.");
  });
});
