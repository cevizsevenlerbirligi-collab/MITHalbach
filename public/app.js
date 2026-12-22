"use strict";

const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));
const state = { fieldResult: null, halbachResult: null, magnetCount: 0 };
const MAX_MAGNETS = 12;

function setStatus(element, message, status = "idle") {
  element.textContent = message;
  element.dataset.state = status;
}

function numberValue(root, name) {
  const input = $(`[name="${name}"]`, root);
  const value = Number(input.value);
  if (!Number.isFinite(value)) {
    input.focus();
    throw new Error(`${input.labels?.[0]?.textContent || name} must be a finite number.`);
  }
  return value;
}

function createNumberField(labelText, name, value, min, max, step, unit = "") {
  const label = document.createElement("label");
  label.className = "field-control";
  const title = document.createElement("span");
  title.textContent = labelText;
  if (unit) {
    const abbr = document.createElement("abbr");
    abbr.title = unit;
    abbr.textContent = unit;
    title.append(" ", abbr);
  }
  const input = document.createElement("input");
  input.type = "number";
  input.name = name;
  input.value = String(value);
  input.min = String(min);
  input.max = String(max);
  input.step = String(step);
  input.required = true;
  label.append(title, input);
  return label;
}

function createMagnetCard(index, values) {
  const card = document.createElement("fieldset");
  card.className = "magnet-card";
  card.dataset.magnetId = `M${index + 1}`;
  const legend = document.createElement("legend");
  legend.textContent = `Magnet M${index + 1}`;
  card.append(legend);

  const head = document.createElement("div");
  head.className = "magnet-card-head";
  const note = document.createElement("p");
  note.textContent = "Rectangular prism · local dimensions";
  head.append(note);
  if (index > 0) {
    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "button button-secondary remove-magnet";
    remove.textContent = "Remove";
    remove.setAttribute("aria-label", `Remove magnet M${index + 1}`);
    remove.addEventListener("click", () => {
      card.remove();
      renumberMagnets();
    });
    head.append(remove);
  }
  card.append(head);

  const fields = document.createElement("div");
  fields.className = "input-grid";
  const definitions = [
    ["Centre X", "center-x", values.x, -500, 500, 1, "mm"],
    ["Centre Y", "center-y", values.y, -500, 500, 1, "mm"],
    ["Centre Z", "center-z", values.z, -500, 500, 1, "mm"],
    ["Size X", "size-x", values.dx, 1, 200, 0.5, "mm"],
    ["Size Y", "size-y", values.dy, 1, 200, 0.5, "mm"],
    ["Size Z", "size-z", values.dz, 1, 200, 0.5, "mm"],
    ["Geometry angle", "geometry-angle", values.geometryAngle, -360, 360, 1, "degrees"],
    ["Magnetization", "magnetization", values.magnitude, 0.001, 2000, 0.001, "kA/m"],
    ["Magnetization angle", "magnetization-angle", values.angle, -360, 360, 1, "degrees"],
  ];
  for (const [label, name, value, min, max, step, unit] of definitions) {
    fields.append(createNumberField(label, name, value, min, max, step, unit));
  }
  card.append(fields);
  return card;
}

function renumberMagnets() {
  const cards = $$(".magnet-card", $("#magnet-list"));
  cards.forEach((card, index) => {
    card.dataset.magnetId = `M${index + 1}`;
    $("legend", card).textContent = `Magnet M${index + 1}`;
    const remove = $(".remove-magnet", card);
    if (remove) remove.setAttribute("aria-label", `Remove magnet M${index + 1}`);
  });
  state.magnetCount = cards.length;
  $("#add-magnet").disabled = state.magnetCount >= MAX_MAGNETS;
}

function addMagnet(values) {
  if (state.magnetCount >= MAX_MAGNETS) return;
  $("#magnet-list").append(createMagnetCard(state.magnetCount, values));
  renumberMagnets();
}

function radians(degrees) {
  return degrees * Math.PI / 180;
}

function metres(millimetres) {
  return millimetres / 1000;
}

function readFieldRequest() {
  const form = $("#field-form");
  const magnets = $$(".magnet-card", $("#magnet-list")).map((card) => ({
    magnet_id: card.dataset.magnetId,
    center_m: [
      metres(numberValue(card, "center-x")),
      metres(numberValue(card, "center-y")),
      metres(numberValue(card, "center-z")),
    ],
    dimensions_m: [
      metres(numberValue(card, "size-x")),
      metres(numberValue(card, "size-y")),
      metres(numberValue(card, "size-z")),
    ],
    geometry_angle_rad: radians(numberValue(card, "geometry-angle")),
    magnetization_magnitude_Am: numberValue(card, "magnetization") * 1000,
    magnetization_angle_rad: radians(numberValue(card, "magnetization-angle")),
  }));
  const span = metres(numberValue(form, "span"));
  const divisions = Math.trunc(numberValue(form, "samples"));
  return {
    schema_version: "1",
    magnets,
    grid: {
      x_min_m: -span / 2,
      x_max_m: span / 2,
      y_min_m: -span / 2,
      y_max_m: span / 2,
      z_m: metres(numberValue(form, "plane-z")),
      n_x: divisions,
      n_y: divisions,
    },
  };
}

async function postJson(path, payload) {
  const controller = new AbortController();
  const timeout = window.setTimeout(() => controller.abort(), 20000);
  try {
    const response = await fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
      cache: "no-store",
      signal: controller.signal,
    });
    let body;
    try {
      body = await response.json();
    } catch {
      throw new Error(`The calculation service returned an unreadable response (${response.status}).`);
    }
    if (!response.ok) {
      throw new Error(body.error || `The calculation was rejected (${response.status}).`);
    }
    return body;
  } finally {
    window.clearTimeout(timeout);
  }
}

function formatNumber(value, digits = 4) {
  return typeof value === "number" && Number.isFinite(value)
    ? value.toLocaleString(undefined, { maximumFractionDigits: digits, minimumFractionDigits: 0 })
    : "—";
}

function appendSummary(container, label, value, unit) {
  const item = document.createElement("div");
  item.className = "summary-item";
  const name = document.createElement("span");
  name.textContent = label;
  const result = document.createElement("strong");
  result.textContent = `${formatNumber(value)}${unit ? ` ${unit}` : ""}`;
  item.append(name, result);
  container.append(item);
}

function magnitudeColor(fraction) {
  const stops = [
    [0, [16, 36, 58]],
    [0.48, [21, 127, 154]],
    [0.76, [106, 221, 223]],
    [1, [240, 185, 104]],
  ];
  const value = Math.max(0, Math.min(1, fraction));
  let left = stops[0];
  let right = stops[stops.length - 1];
  for (let index = 1; index < stops.length; index += 1) {
    if (value <= stops[index][0]) {
      left = stops[index - 1];
      right = stops[index];
      break;
    }
  }
  const mix = (value - left[0]) / (right[0] - left[0] || 1);
  const channels = left[1].map((channel, index) =>
    Math.round(channel + (right[1][index] - channel) * mix));
  return `rgb(${channels[0]} ${channels[1]} ${channels[2]})`;
}

function fieldValues(result, component) {
  if (component === "magnitude") return result.grid.magnitude_T;
  const index = { bx: 0, by: 1, bz: 2 }[component];
  return result.grid.field_B_T.map((row) => row.map((vector) => vector[index]));
}

function drawFieldMap(result) {
  const canvas = $("#field-map");
  const context = canvas.getContext("2d");
  if (!context) throw new Error("This browser cannot draw the field map.");
  const component = $("#field-component")?.value || "magnitude";
  const values = fieldValues(result, component);
  const rows = values.length;
  const columns = values[0].length;
  const isMagnitude = component === "magnitude";
  const extrema = values.flat();
  const maximum = isMagnitude ? Math.max(...extrema) : Math.max(...extrema.map(Math.abs));
  const minimum = isMagnitude ? Math.min(...extrema) : -maximum;
  const cellWidth = canvas.width / columns;
  const cellHeight = canvas.height / rows;
  context.clearRect(0, 0, canvas.width, canvas.height);
  values.forEach((row, y) => row.forEach((value, x) => {
    const fraction = maximum === minimum ? 0.5 : isMagnitude
      ? (value - minimum) / (maximum - minimum)
      : (value + maximum) / (2 * maximum || 1);
    context.fillStyle = magnitudeColor(fraction);
    context.fillRect(x * cellWidth, y * cellHeight, Math.ceil(cellWidth), Math.ceil(cellHeight));
  }));
  context.strokeStyle = "rgba(231, 238, 245, 0.28)";
  context.lineWidth = 1;
  context.strokeRect(0.5, 0.5, canvas.width - 1, canvas.height - 1);
  $("#map-min").textContent = formatNumber(minimum * 1000, 3);
  $("#map-max").textContent = formatNumber((isMagnitude ? maximum : maximum) * 1000, 3);
  const unit = isMagnitude ? "|B|" : component.toUpperCase();
  $("#map-scale-title").textContent = `${unit} scale (mT)`;
  $("#map-caption").textContent =
    `${unit} on the XY plane at z = ${formatNumber(result.grid.z_m * 1000, 2)} mm; ${columns} × ${rows} calculated samples. ${isMagnitude ? "Colour encodes magnitude." : "Colour encodes signed component; scale is symmetric about zero."}`;
}

function updateProbe(result) {
  const xInput = $("#probe-x"), yInput = $("#probe-y");
  if (!xInput || !yInput) return;
  const grid = result.input.grid;
  const nx = grid.n_x, ny = grid.n_y;
  const xRequested = Number(xInput.value) / 1000;
  const yRequested = Number(yInput.value) / 1000;
  const ix = Math.max(0, Math.min(nx - 1, Math.round((xRequested - grid.x_min_m) / (grid.x_max_m - grid.x_min_m) * (nx - 1))));
  const iy = Math.max(0, Math.min(ny - 1, Math.round((yRequested - grid.y_min_m) / (grid.y_max_m - grid.y_min_m) * (ny - 1))));
  const vector = result.grid.field_B_T[iy][ix];
  const magnitude = Math.hypot(...vector);
  const actualX = grid.x_min_m + ix * (grid.x_max_m - grid.x_min_m) / (nx - 1);
  const actualY = grid.y_min_m + iy * (grid.y_max_m - grid.y_min_m) / (ny - 1);
  const cells = [...vector, magnitude].map((value) => formatNumber(value * 1000, 6));
  const row = document.createElement("tr");
  for (const value of cells) { const cell = document.createElement("td"); cell.textContent = value; row.append(cell); }
  $("#field-components").replaceChildren(row);
  $("#probe-status").textContent = `Nearest grid sample: x=${formatNumber(actualX * 1000, 2)} mm, y=${formatNumber(actualY * 1000, 2)} mm; z=${formatNumber(grid.z_m * 1000, 2)} mm.`;
}

function showMetadata(container, entries) {
  container.replaceChildren();
  const list = document.createElement("dl");
  list.className = "metadata-list";
  for (const [label, value] of entries) {
    const term = document.createElement("dt");
    term.textContent = label;
    const description = document.createElement("dd");
    description.textContent = String(value);
    list.append(term, description);
  }
  container.append(list);
}

function showFieldResult(result) {
  state.fieldResult = result;
  $("#field-empty").hidden = true;
  $("#field-output").hidden = false;
  drawFieldMap(result);
  const summary = $("#field-summary");
  summary.replaceChildren();
  appendSummary(summary, "Mean |B|", result.summary.mean_magnitude_T * 1000, "mT");
  appendSummary(summary, "Maximum |B|", result.summary.maximum_magnitude_T * 1000, "mT");
  appendSummary(summary, "Grid samples", result.reproducibility.grid_points, "");

  updateProbe(result);

  showMetadata($("#field-metadata"), [
    ["Model", result.model_id],
    ["Engine version", result.reproducibility.engine_version],
    ["Solver", result.reproducibility.solver],
    ["Input SHA-256", result.input_sha256],
    ["Evidence", result.evidence_status],
    ["Maximum location (m)", result.summary.maximum_location_m.join(", ")],
  ]);
  $("#field-json").textContent = JSON.stringify(result, null, 2);
  $("#field-download").disabled = false;
}

function makeDefaultFieldArrangement() {
  addMagnet({
    x: -15, y: 0, z: 0, dx: 10, dy: 10, dz: 10,
    geometryAngle: 0, magnitude: 800, angle: 0,
  });
  addMagnet({
    x: 15, y: 0, z: 0, dx: 10, dy: 10, dz: 10,
    geometryAngle: 0, magnitude: 800, angle: 180,
  });
}

function existingHalbachAngles() {
  return $$(".angle-control input", $("#angle-list")).map((input) => Number(input.value));
}

function renderAngleInputs(count, angleValues = existingHalbachAngles()) {
  const container = $("#angle-list");
  container.replaceChildren();
  for (let index = 0; index < count; index += 1) {
    const label = document.createElement("label");
    label.className = "angle-control";
    const title = document.createElement("span");
    title.textContent = `M${String(index + 1).padStart(2, "0")} · local angle (°)`;
    const input = document.createElement("input");
    input.type = "number";
    input.name = `angle-${index}`;
    input.min = "-360";
    input.max = "360";
    input.step = "1";
    input.required = true;
    input.value = String(angleValues[index] ?? (360 * index / count));
    label.append(title, input);
    container.append(label);
  }
  drawHalbachDiagram();
}

function drawHalbachDiagram() {
  const canvas = $("#halbach-angle-diagram");
  if (!canvas) return;
  const context = canvas.getContext("2d");
  if (!context) return;
  const angles = existingHalbachAngles();
  const count = angles.length;
  const phase = radians(Number($("#halbach-form [name='rotor-phase']").value) || 0);
  const cx = canvas.width / 2, cy = canvas.height / 2, radius = 88;
  context.clearRect(0, 0, canvas.width, canvas.height);
  context.strokeStyle = "rgba(105, 151, 175, .45)";
  context.lineWidth = 1.5;
  context.beginPath(); context.arc(cx, cy, radius, 0, Math.PI * 2); context.stroke();
  context.beginPath(); context.arc(cx, cy, 5, 0, Math.PI * 2); context.fillStyle = "#53d4e4"; context.fill();
  for (let index = 0; index < count; index += 1) {
    const azimuth = 2 * Math.PI * index / count + phase;
    const x = cx + radius * Math.cos(azimuth), y = cy + radius * Math.sin(azimuth);
    const direction = azimuth + radians(angles[index] ?? 0);
    context.save(); context.translate(x, y); context.rotate(azimuth);
    context.fillStyle = "#263f55"; context.strokeStyle = "#73a9bb"; context.lineWidth = 2;
    context.fillRect(-13, -8, 26, 16); context.strokeRect(-13, -8, 26, 16);
    context.restore();
    const length = 31, x2 = x + length * Math.cos(direction), y2 = y + length * Math.sin(direction);
    context.strokeStyle = "#62d9e6"; context.fillStyle = "#62d9e6"; context.lineWidth = 3;
    context.beginPath(); context.moveTo(x, y); context.lineTo(x2, y2); context.stroke();
    const head = 8, side = 0.48;
    context.beginPath();
    context.moveTo(x2, y2);
    context.lineTo(x2 - head * Math.cos(direction - side), y2 - head * Math.sin(direction - side));
    context.lineTo(x2 - head * Math.cos(direction + side), y2 - head * Math.sin(direction + side));
    context.closePath(); context.fill();
    context.fillStyle = "#b9cbd7"; context.font = "12px Segoe UI, sans-serif";
    context.textAlign = "center"; context.fillText(`M${String(index + 1).padStart(2, "0")}`, x + 22 * Math.cos(azimuth), y + 22 * Math.sin(azimuth) + 4);
  }
  context.fillStyle = "#7894a8"; context.font = "11px Segoe UI, sans-serif";
  context.textAlign = "left"; context.fillText("Radial placement · local magnetization angles", 16, canvas.height - 18);
}

function readHalbachRequest() {
  const form = $("#halbach-form");
  const count = Math.trunc(numberValue(form, "count"));
  const angles = $$(".angle-control input", $("#angle-list")).map((input) => {
    const degrees = Number(input.value);
    if (!Number.isFinite(degrees)) {
      input.focus();
      throw new Error("Every magnetization angle must be a finite number.");
    }
    return radians(degrees);
  });
  return {
    schema_version: "1",
    ring: {
      ring_id: "RING",
      count,
      radius_m: metres(numberValue(form, "radius")),
      z_center_m: metres(numberValue(form, "z-center")),
      dimensions_m: [
        metres(numberValue(form, "dimension-r")),
        metres(numberValue(form, "dimension-t")),
        metres(numberValue(form, "dimension-z")),
      ],
      magnetization_magnitude_Am: numberValue(form, "magnetization") * 1000,
      rotor_phase_rad: radians(numberValue(form, "rotor-phase")),
      magnetization_angles_rad: angles,
    },
    objective_weights: {
      focus: numberValue(form, "weight-focus"),
      homogeneity: numberValue(form, "weight-homogeneity"),
      direction: numberValue(form, "weight-direction"),
    },
    optimization: { max_sweeps: 1 },
  };
}

function comparisonCell(value, unit = "") {
  return `${formatNumber(value, 6)}${unit ? ` ${unit}` : ""}`;
}

function showHalbachResult(result) {
  state.halbachResult = result;
  $("#halbach-empty").hidden = true;
  $("#halbach-output").hidden = false;
  const labels = [
    ["Integrated focus ratio η", "integrated_focus_ratio_eta", ""],
    ["Target inhomogeneity Hrel", "target_relative_magnitude_inhomogeneity_Hrel", ""],
    ["Mean direction deviation", "target_mean_direction_deviation_deg", "°"],
  ];
  const body = $("#halbach-comparison");
  body.replaceChildren();
  for (const [label, key, unit] of labels) {
    const row = document.createElement("tr");
    const title = document.createElement("th");
    title.scope = "row";
    title.textContent = label;
    row.append(title);
    for (const value of [
      result.comparison[key].baseline,
      result.comparison[key].optimized,
      result.comparison[key].change,
    ]) {
      const cell = document.createElement("td");
      cell.textContent = comparisonCell(value, unit);
      row.append(cell);
    }
    body.append(row);
  }
  $("#optimized-angles").textContent = result.optimized.magnetization_angles_rad
    .map((angle, index) => `M${String(index + 1).padStart(2, "0")}: ${formatNumber(angle * 180 / Math.PI, 2)}°`)
    .join(" · ");
  $("#halbach-caveat").textContent =
    `${result.optimized.warning} Search score: ${formatNumber(result.optimized.objective_score, 6)}. ${result.reproducibility.evaluations} model evaluations at ${result.reproducibility.target_resolution.join(" × ")} quadrature per region.`;
  showMetadata($("#halbach-metadata"), [
    ["Model", result.model_id],
    ["Engine version", result.reproducibility.engine_version],
    ["Optimizer", result.reproducibility.optimizer_method],
    ["Target region", JSON.stringify(result.reproducibility.target_region)],
    ["Leakage region", JSON.stringify(result.reproducibility.leakage_region)],
    ["Input SHA-256", result.input_sha256],
    ["Regions SHA-256", result.reproducibility.regions_sha256],
    ["Evidence", result.evidence_status],
  ]);
  $("#halbach-json").textContent = JSON.stringify(result, null, 2);
  $("#halbach-download").disabled = false;
  $("#load-baseline").disabled = false;
  $("#load-candidate").disabled = false;
}

function downloadJson(value, filename) {
  const blob = new Blob([JSON.stringify(value, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.hidden = true;
  document.body.append(link);
  link.click();
  link.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function loadHalbachIntoField(useCandidate) {
  const result = state.halbachResult;
  if (!result) return;
  const ring = result.input.ring;
  const angles = useCandidate
    ? result.optimized.magnetization_angles_rad
    : result.baseline.magnetization_angles_rad;
  $("#magnet-list").replaceChildren();
  state.magnetCount = 0;
  for (let index = 0; index < ring.count; index += 1) {
    const localAzimuth = 2 * Math.PI * index / ring.count;
    const globalAzimuth = localAzimuth + ring.rotor_phase_rad;
    addMagnet({
      x: ring.radius_m * Math.cos(globalAzimuth) * 1000,
      y: ring.radius_m * Math.sin(globalAzimuth) * 1000,
      z: ring.z_center_m * 1000,
      dx: ring.dimensions_m[0] * 1000,
      dy: ring.dimensions_m[1] * 1000,
      dz: ring.dimensions_m[2] * 1000,
      geometryAngle: globalAzimuth * 180 / Math.PI,
      magnitude: ring.magnetization_magnitude_Am / 1000,
      angle: (globalAzimuth + angles[index]) * 180 / Math.PI,
    });
  }
  const upperSurfaceMm = ring.z_center_m * 1000 + ring.dimensions_m[2] * 500 + 5;
  $("#field-form [name='plane-z']").value = String(upperSurfaceMm);
  $("#field-form [name='span']").value = String(Math.min(500, Math.max(120, ring.radius_m * 3000)));
  $("#field-form [name='samples']").value = "17";
  $("#field-lab").scrollIntoView({ behavior: "smooth", block: "start" });
  setStatus($("#field-status"), "Arrangement loaded. Run the field calculation to see the sampled map.", "idle");
}

async function checkService() {
  const indicator = $("#service-state");
  try {
    const response = await fetch("/api/health", { cache: "no-store" });
    if (!response.ok) throw new Error("Health endpoint unavailable");
    const body = await response.json();
    if (body.api_version !== "v1" || body.scientific_engine !== "not_executed") {
      throw new Error("Unexpected health response");
    }
    indicator.textContent = "Calculation service reachable";
    indicator.dataset.state = "online";
  } catch {
    indicator.textContent = "Calculation service unavailable";
    indicator.dataset.state = "offline";
  }
}

$("#add-magnet").addEventListener("click", () => addMagnet({
  x: 0, y: 0, z: 0, dx: 10, dy: 10, dz: 10,
  geometryAngle: 0, magnitude: 800, angle: 0,
}));

$("#field-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const button = $("#field-submit");
  button.disabled = true;
  button.textContent = "Calculating field…";
  setStatus($("#field-status"), "Validating geometry and calculating the analytic field…", "idle");
  try {
    const result = await postJson("/api/v1/field", readFieldRequest());
    showFieldResult(result);
    setStatus($("#field-status"), "Calculation complete. Output is a model result, not a measurement.", "success");
  } catch (error) {
    setStatus($("#field-status"), error.name === "AbortError"
      ? "The request timed out. Reduce the sample grid and try again."
      : error.message, "error");
  } finally {
    button.disabled = false;
    button.textContent = "Calculate field";
  }
});

$("#ring-count").addEventListener("change", (event) => {
  renderAngleInputs(Number(event.target.value));
});
$("#angle-list").addEventListener("input", drawHalbachDiagram);
$("#halbach-form [name='rotor-phase']").addEventListener("input", drawHalbachDiagram);

$("#halbach-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const button = $("#halbach-submit");
  button.disabled = true;
  button.textContent = "Evaluating bounded search…";
  setStatus($("#halbach-status"), "Evaluating the baseline and one deterministic local search pass…", "idle");
  try {
    const result = await postJson("/api/v1/halbach", readHalbachRequest());
    showHalbachResult(result);
    setStatus($("#halbach-status"), "Comparison complete. The candidate is a local-search result, not a global optimum.", "success");
  } catch (error) {
    setStatus($("#halbach-status"), error.name === "AbortError"
      ? "The request timed out. Reduce the magnet count and try again."
      : error.message, "error");
  } finally {
    button.disabled = false;
    button.textContent = "Compare and search angles";
  }
});

$("#field-component").addEventListener("change", () => { if (state.fieldResult) drawFieldMap(state.fieldResult); });
$("#probe-x").addEventListener("change", () => { if (state.fieldResult) updateProbe(state.fieldResult); });
$("#probe-y").addEventListener("change", () => { if (state.fieldResult) updateProbe(state.fieldResult); });
$("#field-download").addEventListener("click", () => {
  if (state.fieldResult) downloadJson(state.fieldResult, "mithalbach-field-result.json");
});
$("#halbach-download").addEventListener("click", () => {
  if (state.halbachResult) downloadJson(state.halbachResult, "mithalbach-halbach-result.json");
});
$("#load-baseline").addEventListener("click", () => loadHalbachIntoField(false));
$("#load-candidate").addEventListener("click", () => loadHalbachIntoField(true));

document.addEventListener("click", (event) => {
  const link = event.target.closest(".primary-nav a");
  if (!link) return;
  $$(".primary-nav a").forEach((item) => item.removeAttribute("aria-current"));
  link.setAttribute("aria-current", "location");
});

makeDefaultFieldArrangement();
renderAngleInputs(Number($("#ring-count").value));
checkService();
