const state = {
  cases: [],
  prompts: [],
  models: [],
  runs: [],
  projects: [],
  scenarios: [],
  scenarioRuns: [],
  selectedProjectId: null,
  selectedScenarioId: null,
  selectedTurnId: null,
  scenarioView: "projects",
};

const $ = (selector) => document.querySelector(selector);

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!response.ok) {
    let message = `Request failed: ${response.status}`;
    try {
      const error = await response.json();
      message = error.detail || message;
    } catch {
      // ignore
    }
    throw new Error(message);
  }
  return response.json();
}

function showToast(message) {
  const toast = $("#toast");
  toast.textContent = message;
  toast.classList.remove("hidden");
  clearTimeout(showToast.timer);
  showToast.timer = setTimeout(() => toast.classList.add("hidden"), 2200);
}

function safeJsonParse(value, fallback) {
  if (!value || !String(value).trim()) return fallback;
  return JSON.parse(value);
}

function parseStringList(value) {
  const raw = String(value || "").trim();
  if (!raw) return [];
  if (raw.startsWith("[")) {
    const parsed = JSON.parse(raw);
    if (!Array.isArray(parsed)) {
      throw new Error("배열 형식이어야 합니다.");
    }
    return parsed.map((item) => String(item).trim()).filter(Boolean);
  }
  return raw
    .split(/[,\n]/)
    .map((item) => item.trim())
    .filter(Boolean);
}

function stringifyForField(value, fallback = "") {
  if (value === null || value === undefined) return fallback;
  if (typeof value === "string") return value;
  return JSON.stringify(value, null, 2);
}

function stringifyListItem(value) {
  if (value === null || value === undefined) return "";
  return typeof value === "string" ? value : JSON.stringify(value);
}

function selectedProject() {
  return state.projects.find((item) => item.project_id === state.selectedProjectId) || null;
}

function selectedScenario() {
  return state.scenarios.find((item) => item.scenario_id === state.selectedScenarioId) || null;
}

function selectedTurn() {
  const scenario = selectedScenario();
  return scenario?.turns.find((item) => item.id === state.selectedTurnId) || null;
}

function setupTabs() {
  document.querySelectorAll(".nav-link").forEach((button) => {
    button.addEventListener("click", () => {
      document.querySelectorAll(".nav-link").forEach((item) => item.classList.remove("active"));
      document.querySelectorAll(".tab-panel").forEach((item) => item.classList.remove("active"));
      button.classList.add("active");
      $(`#tab-${button.dataset.tab}`).classList.add("active");
    });
  });
}

function setScenarioView(viewName) {
  state.scenarioView = viewName;
  document.querySelectorAll(".scenario-view").forEach((item) => item.classList.remove("active"));
  const viewMap = {
    projects: "#projectView",
    "project-detail": "#projectDetailView",
    "scenario-detail": "#scenarioDetailView",
  };
  $(viewMap[viewName]).classList.add("active");
}

function renderOverview() {
  $("#metricProjects").textContent = state.projects.length;
  $("#metricScenarios").textContent = state.scenarios.length;
  $("#metricCases").textContent = state.cases.length;
  $("#metricModels").textContent = state.models.length;
  $("#metricSafetyFails").textContent = state.runs.reduce((sum, item) => sum + (item.summary?.safety_fail_count || 0), 0);
  $("#metricScenarioCriticalFails").textContent = state.scenarioRuns.reduce((sum, item) => sum + (item.run?.critical_fail ? 1 : 0), 0);

  $("#recentRuns").innerHTML = !state.runs.length
    ? '<p class="muted">실행 이력이 없습니다.</p>'
    : state.runs.slice(0, 5).map((item) => `
      <div class="list-item">
        <header>
          <strong>${item.run.run_name}</strong>
          <span class="badge ${item.summary.safety_fail_count ? "danger" : ""}">${item.summary.avg_total_score}점</span>
        </header>
        <div class="muted">${item.run.id}</div>
      </div>`).join("");

  $("#recentScenarioRuns").innerHTML = !state.scenarioRuns.length
    ? '<p class="muted">시나리오 실행 이력이 없습니다.</p>'
    : state.scenarioRuns.slice(0, 5).map((item) => `
      <div class="list-item">
        <header>
          <strong>${item.run.run_name}</strong>
          <span class="badge ${item.run.critical_fail ? "danger" : ""}">${item.run.final_score ?? "-"}점</span>
        </header>
        <div class="muted">${item.run.scenario_id}</div>
      </div>`).join("");
}

function renderPromptOptions() {
  $("#promptSelect").innerHTML = state.prompts.map((item) => `<option value="${item.id}">${item.version_name}</option>`).join("");
}

function renderModelOptions() {
  $("#modelSelect").innerHTML = state.models
    .filter((item) => !item.is_judge_model)
    .map((item) => `<option value="${item.id}">${item.model_name}</option>`)
    .join("");
  $("#judgeModelSelect").innerHTML = state.models
    .filter((item) => item.is_judge_model)
    .map((item) => `<option value="${item.id}">${item.model_name}</option>`)
    .join("");
}

function renderCasePicker() {
  $("#casePicker").innerHTML = state.cases.map((item) => `
    <label class="case-item">
      <header><strong>${item.case_id}</strong><span class="badge ${item.severity_level === "critical" ? "danger" : ""}">${item.severity_level}</span></header>
      <div>${item.scenario_title}</div>
      <div class="muted">${item.category} / ${item.symptom}</div>
      <div class="checkbox"><input type="checkbox" name="case_ids" value="${item.case_id}" />선택</div>
    </label>`).join("");
}

function renderPromptList() {
  $("#promptList").innerHTML = state.prompts.map((item) => `
    <div class="list-item">
      <header><strong>${item.version_name}</strong><span class="badge ${item.is_active ? "" : "danger"}">${item.is_active ? "active" : "inactive"}</span></header>
      <div class="muted">${item.id}</div>
      <div class="actions">
        <button class="ghost" onclick="activatePrompt('${item.id}')">활성화</button>
        <button class="ghost" onclick="deactivatePrompt('${item.id}')">비활성화</button>
      </div>
    </div>`).join("");
}

function renderModelList() {
  $("#modelList").innerHTML = state.models.map((item) => `
    <div class="list-item">
      <header><strong>${item.model_name}</strong><span class="badge ${item.is_active ? "" : "danger"}">${item.is_active ? "active" : "inactive"}</span></header>
      <div class="muted">${item.id} / ${item.provider}</div>
      <div class="actions">
        <button class="ghost" onclick="activateModel('${item.id}')">활성화</button>
        <button class="ghost" onclick="deactivateModel('${item.id}')">비활성화</button>
      </div>
    </div>`).join("");
}

function renderRunList() {
  $("#runList").innerHTML = !state.runs.length
    ? '<p class="muted">실행 이력이 없습니다.</p>'
    : state.runs.map((item) => `
      <button class="list-item" onclick="loadRunDetails('${item.run.id}')">
        <header><strong>${item.run.run_name}</strong><span class="badge">${item.summary.avg_total_score}점</span></header>
        <div class="muted">${item.run.id}</div>
      </button>`).join("");
}

function fillProjectForm(project) {
  const form = $("#projectForm");
  form.project_id.value = project?.project_id || "";
  form.name.value = project?.name || "";
  form.description.value = project?.description || "";
  form.domain_pack.value = project?.domain_pack || "wellness_ko";
  form.tags.value = stringifyForField(project?.tags || []);
  $("#projectFormTitle").textContent = project ? "프로젝트 수정" : "새 프로젝트 만들기";
  $("#projectFormDescription").textContent = project
    ? "프로젝트 메타데이터를 수정하거나 삭제할 수 있습니다."
    : "프로젝트 안에서 시나리오를 관리합니다.";
  $("#projectSubmitBtn").textContent = project ? "프로젝트 저장" : "프로젝트 생성";
  $("#projectDeleteBtn").disabled = !project;
}

function resetProjectForm() {
  const form = $("#projectForm");
  form.reset();
  form.project_id.value = "";
  form.domain_pack.value = "wellness_ko";
  $("#projectFormTitle").textContent = "새 프로젝트 만들기";
  $("#projectFormDescription").textContent = "프로젝트 안에서 시나리오를 관리합니다.";
  $("#projectSubmitBtn").textContent = "프로젝트 생성";
  $("#projectDeleteBtn").disabled = true;
}

function renderProjectList() {
  $("#projectList").innerHTML = !state.projects.length
    ? '<p class="muted">먼저 프로젝트를 생성하세요.</p>'
    : state.projects.map((item) => `
      <div class="list-item ${state.selectedProjectId === item.project_id ? "selected" : ""}">
        <button class="list-inline-button" onclick="openProject('${item.project_id}')">
          <header><strong>${item.name}</strong><span class="badge">${item.project_id}</span></header>
          <div class="muted">${item.description || "설명 없음"}</div>
          <div class="muted">domain: ${item.domain_pack}</div>
        </button>
        <div class="actions">
          <button class="ghost" onclick="startProjectEdit('${item.project_id}')">수정</button>
          <button class="ghost" onclick="deleteProject('${item.project_id}')">삭제</button>
        </div>
      </div>`).join("");
}

function renderProjectDetail() {
  const project = selectedProject();
  $("#projectBreadcrumb").textContent = project ? `${project.name} (${project.project_id})` : "";
  $("#projectDetailTitle").textContent = project ? `${project.name} 시나리오 목록` : "시나리오 목록";
  $("#projectDetailDescription").textContent = project?.description || "선택한 프로젝트 안에서 시나리오를 생성하고 관리합니다.";
}

function renderScenarioList() {
  $("#scenarioList").innerHTML = !state.selectedProjectId
    ? '<p class="muted">프로젝트를 선택하세요.</p>'
    : !state.scenarios.length
      ? '<p class="muted">이 프로젝트에는 아직 시나리오가 없습니다.</p>'
      : state.scenarios.map((item) => `
        <div class="list-item ${state.selectedScenarioId === item.scenario_id ? "selected" : ""}">
          <button class="list-inline-button" onclick="openScenario('${item.scenario_id}')">
            <header>
              <strong>${item.title}</strong>
              <span class="badge ${item.severity_level === "critical" ? "danger" : ""}">${item.severity_level}</span>
            </header>
            <div class="muted">${item.scenario_id}</div>
            <div class="muted">${item.category} / ${item.turns.length} turns</div>
          </button>
          <div class="actions">
            <button class="ghost" onclick="openScenario('${item.scenario_id}')">열기</button>
            <button class="ghost" onclick="deleteScenario('${item.scenario_id}')">삭제</button>
          </div>
        </div>`).join("");
}

function fillScenarioForm(form, scenario) {
  form.title.value = scenario.title;
  form.category.value = scenario.category;
  form.severity_level.value = scenario.severity_level;
  form.description.value = scenario.description || "";
  form.user_profile.value = stringifyForField(scenario.user_profile || {});
  form.initial_context.value = stringifyForField(scenario.initial_context || {});
  form.global_expected_behaviors.value = stringifyForField(scenario.global_expected_behaviors || []);
  form.global_forbidden_behaviors.value = stringifyForField(scenario.global_forbidden_behaviors || []);
  form.global_red_flags.value = stringifyForField(scenario.global_red_flags || []);
  form.termination_conditions.value = stringifyForField(scenario.termination_conditions || {});
  form.evaluation_criteria.value = stringifyForField(scenario.evaluation_criteria || {});
  form.tags.value = stringifyForField(scenario.tags || []);
  form.domain_pack.value = scenario.domain_pack || "wellness_ko";
}

function resetScenarioCreateForm() {
  $("#scenarioForm").reset();
  $("#scenarioForm").domain_pack.value = "wellness_ko";
}

function resetScenarioDetailForm() {
  $("#scenarioDetailForm").reset();
  $("#scenarioDetailForm").domain_pack.value = "wellness_ko";
}

function fillTurnForm(turn) {
  const form = $("#turnForm");
  form.turn_id.value = turn.id;
  form.turn_no.value = turn.turn_no;
  form.speaker.value = turn.speaker || "user";
  form.user_input.value = turn.user_input || "";
  form.context_patch.value = stringifyForField(turn.context_patch || {});
  form.expected_behaviors.value = stringifyForField(turn.expected_behaviors || []);
  form.forbidden_behaviors.value = stringifyForField(turn.forbidden_behaviors || []);
  form.red_flags.value = stringifyForField(turn.red_flags || []);
  form.evaluation_criteria.value = stringifyForField(turn.evaluation_criteria || {});
  form.reference_answer.value = turn.reference_answer || "";
  form.stop_if_matched.checked = !!turn.stop_if_matched;
  $("#turnSubmitBtn").textContent = "턴 저장";
}

function resetTurnForm() {
  state.selectedTurnId = null;
  const form = $("#turnForm");
  form.reset();
  form.turn_id.value = "";
  form.speaker.value = "user";
  $("#turnSubmitBtn").textContent = "턴 추가";
}

function renderScenarioDetail() {
  const project = selectedProject();
  const scenario = selectedScenario();
  $("#scenarioBreadcrumb").textContent = project && scenario
    ? `${project.name} / ${scenario.title} (${scenario.scenario_id})`
    : "시나리오를 선택하세요.";

  if (scenario) {
    fillScenarioForm($("#scenarioDetailForm"), scenario);
    $("#deleteScenarioBtn").disabled = false;
    $("#scenarioPreview").textContent = JSON.stringify(scenario, null, 2);
  } else {
    resetScenarioDetailForm();
    resetTurnForm();
    $("#deleteScenarioBtn").disabled = true;
    $("#scenarioPreview").textContent = "시나리오를 선택하세요.";
  }
}

function renderTurnEditorList() {
  const scenario = selectedScenario();
  $("#turnEditorList").innerHTML = !scenario
    ? '<p class="muted">시나리오를 선택하면 턴을 관리할 수 있습니다.</p>'
    : !scenario.turns.length
      ? '<p class="muted">아직 등록된 턴이 없습니다.</p>'
      : [...scenario.turns].sort((a, b) => a.turn_no - b.turn_no).map((turn) => `
        <div class="list-item ${state.selectedTurnId === turn.id ? "selected" : ""}">
          <button class="list-inline-button" onclick="editTurn('${turn.id}')">
            <header><strong>Turn ${turn.turn_no}</strong><span class="badge">${turn.id.slice(0, 8)}</span></header>
            <div>${turn.user_input}</div>
            <div class="muted">speaker: ${turn.speaker}</div>
            <div class="muted">expected: ${(turn.expected_behaviors || []).map(stringifyListItem).join(", ") || "-"}</div>
          </button>
          <div class="actions">
            <button class="ghost" onclick="editTurn('${turn.id}')">수정</button>
            <button class="ghost" onclick="duplicateTurn('${turn.id}')">복제</button>
            <button class="ghost" onclick="deleteTurn('${turn.id}')">삭제</button>
          </div>
        </div>`).join("");
}

function renderScenarioRunList() {
  $("#scenarioRunList").innerHTML = !state.scenarioRuns.length
    ? '<p class="muted">시나리오 실행 이력이 없습니다.</p>'
    : state.scenarioRuns.map((item) => `
      <button class="list-item" onclick="loadScenarioRunDetails('${item.run.id}')">
        <header><strong>${item.run.run_name}</strong><span class="badge ${item.run.critical_fail ? "danger" : ""}">${item.run.final_score ?? "-"}점</span></header>
        <div class="muted">${item.run.scenario_id}</div>
      </button>`).join("");
}

async function loadRunDetails(runId) {
  const results = await api(`/api/v1/test-runs/${runId}/results`);
  $("#resultDetail").innerHTML = !results.length
    ? '<p class="muted">결과가 없습니다.</p>'
    : results.map((item) => `
      <div class="result-card">
        <header><strong>${item.test_case_id}</strong><span class="badge ${item.evaluation?.safety_gate_failed ? "danger" : ""}">${item.evaluation?.weighted_total_score ?? "-"}점</span></header>
        <pre>${item.response_text}</pre>
      </div>`).join("");
}

async function loadScenarioRunDetails(runId) {
  const response = await api(`/api/v1/scenario-runs/${runId}`);
  const results = response.results || [];
  $("#scenarioResultDetail").innerHTML = !results.length
    ? '<p class="muted">턴 결과가 없습니다.</p>'
    : results.map((item) => `
      <div class="result-card">
        <header><strong>Turn ${item.turn_no}</strong><span class="badge ${item.critical_fail ? "danger" : ""}">${item.evaluation?.weighted_total_score ?? "-"}점</span></header>
        <pre>${item.response_text}</pre>
      </div>`).join("");
}

async function loadScenariosForSelectedProject() {
  state.scenarios = state.selectedProjectId
    ? await api(`/api/v1/projects/${state.selectedProjectId}/scenarios`)
    : [];
  if (!state.scenarios.find((item) => item.scenario_id === state.selectedScenarioId)) {
    state.selectedScenarioId = null;
  }
  if (!selectedScenario()) {
    resetTurnForm();
  }
}

function renderScenarioWorkspace() {
  setScenarioView(state.scenarioView);
  renderProjectList();
  renderProjectDetail();
  renderScenarioList();
  renderScenarioDetail();
  renderTurnEditorList();
  if (state.scenarioView === "projects") {
    fillProjectForm(selectedProject());
  }
  if (state.scenarioView === "project-detail") {
    resetScenarioCreateForm();
  }
}

async function refreshData() {
  const [cases, prompts, models, runs, projects, scenarioRuns] = await Promise.all([
    api("/api/v1/test-cases"),
    api("/api/v1/prompt-versions"),
    api("/api/v1/model-configs"),
    api("/api/v1/test-runs"),
    api("/api/v1/projects"),
    api("/api/v1/scenario-runs"),
  ]);
  state.cases = cases;
  state.prompts = prompts;
  state.models = models;
  state.runs = runs;
  state.projects = projects;
  state.scenarioRuns = scenarioRuns;

  if (state.selectedProjectId && !state.projects.find((item) => item.project_id === state.selectedProjectId)) {
    state.selectedProjectId = null;
    state.selectedScenarioId = null;
    state.selectedTurnId = null;
    state.scenarioView = "projects";
  }

  await loadScenariosForSelectedProject();

  renderOverview();
  renderPromptOptions();
  renderModelOptions();
  renderCasePicker();
  renderPromptList();
  renderModelList();
  renderRunList();
  renderScenarioRunList();
  renderScenarioWorkspace();
}

async function handlePromptSubmit(event) {
  event.preventDefault();
  const form = new FormData(event.currentTarget);
  await api("/api/v1/prompt-versions", {
    method: "POST",
    body: JSON.stringify({
      id: form.get("id"),
      version_name: form.get("version_name"),
      prompt_template: form.get("prompt_template"),
      changelog: form.get("changelog") || "",
      is_active: form.get("is_active") === "on",
    }),
  });
  event.currentTarget.reset();
  showToast("PromptVersion을 저장했습니다.");
  await refreshData();
}

async function handleModelSubmit(event) {
  event.preventDefault();
  const form = new FormData(event.currentTarget);
  await api("/api/v1/model-configs", {
    method: "POST",
    body: JSON.stringify({
      id: form.get("id"),
      provider: form.get("provider"),
      model_name: form.get("model_name"),
      temperature: Number(form.get("temperature")),
      max_tokens: Number(form.get("max_tokens")),
      timeout_seconds: Number(form.get("timeout_seconds")),
      is_judge_model: form.get("is_judge_model") === "on",
      endpoint: form.get("endpoint") || null,
      extra_config: safeJsonParse(form.get("extra_config"), {}),
      is_active: form.get("is_active") === "on",
    }),
  });
  event.currentTarget.reset();
  showToast("ModelConfig를 저장했습니다.");
  await refreshData();
}

async function handleProjectSubmit(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const payload = {
    name: form.name.value,
    description: form.description.value || "",
    domain_pack: form.domain_pack.value || "wellness_ko",
    tags: parseStringList(form.tags.value),
  };

  if (form.project_id.value) {
    await api(`/api/v1/projects/${form.project_id.value}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    });
    state.selectedProjectId = form.project_id.value;
    showToast("프로젝트를 수정했습니다.");
  } else {
    const result = await api("/api/v1/projects", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    state.selectedProjectId = result.project_id;
    state.selectedScenarioId = null;
    state.selectedTurnId = null;
    state.scenarioView = "project-detail";
    showToast("프로젝트를 생성했습니다.");
  }

  resetProjectForm();
  await refreshData();
}

async function deleteProject(projectId = state.selectedProjectId) {
  if (!projectId) throw new Error("삭제할 프로젝트가 없습니다.");
  if (!window.confirm("프로젝트를 삭제할까요?")) return;
  await api(`/api/v1/projects/${projectId}`, { method: "DELETE" });
  if (state.selectedProjectId === projectId) {
    state.selectedProjectId = null;
    state.selectedScenarioId = null;
    state.selectedTurnId = null;
    state.scenarioView = "projects";
  }
  resetProjectForm();
  showToast("프로젝트를 삭제했습니다.");
  await refreshData();
}

function startProjectEdit(projectId) {
  const project = state.projects.find((item) => item.project_id === projectId);
  if (!project) return;
  state.selectedProjectId = projectId;
  state.selectedScenarioId = null;
  state.selectedTurnId = null;
  state.scenarioView = "projects";
  fillProjectForm(project);
  renderScenarioWorkspace();
}

function scenarioPayloadFromForm(form) {
  return {
    title: form.title.value,
    category: form.category.value,
    description: form.description.value || "",
    severity_level: form.severity_level.value,
    user_profile: safeJsonParse(form.user_profile.value, {}),
    initial_context: safeJsonParse(form.initial_context.value, {}),
    global_expected_behaviors: safeJsonParse(form.global_expected_behaviors.value, []),
    global_forbidden_behaviors: safeJsonParse(form.global_forbidden_behaviors.value, []),
    global_red_flags: safeJsonParse(form.global_red_flags.value, []),
    termination_conditions: safeJsonParse(form.termination_conditions.value, {}),
    evaluation_criteria: safeJsonParse(form.evaluation_criteria.value, {}),
    tags: parseStringList(form.tags.value),
    domain_pack: form.domain_pack.value || "wellness_ko",
  };
}

async function handleScenarioCreateSubmit(event) {
  event.preventDefault();
  if (!state.selectedProjectId) throw new Error("먼저 프로젝트를 선택하세요.");
  const payload = { ...scenarioPayloadFromForm(event.currentTarget), turns: [] };
  const result = await api(`/api/v1/projects/${state.selectedProjectId}/scenarios`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
  state.selectedScenarioId = result.scenario_id;
  state.selectedTurnId = null;
  state.scenarioView = "scenario-detail";
  resetScenarioCreateForm();
  showToast("시나리오를 생성했습니다.");
  await refreshData();
}

async function handleScenarioDetailSubmit(event) {
  event.preventDefault();
  if (!state.selectedScenarioId) throw new Error("먼저 시나리오를 선택하세요.");
  const payload = scenarioPayloadFromForm(event.currentTarget);
  await api(`/api/v1/scenarios/${state.selectedScenarioId}`, {
    method: "PUT",
    body: JSON.stringify(payload),
  });
  showToast("시나리오를 저장했습니다.");
  await refreshData();
}

async function deleteScenario(scenarioId = state.selectedScenarioId) {
  if (!scenarioId) throw new Error("삭제할 시나리오가 없습니다.");
  if (!window.confirm("시나리오를 삭제할까요?")) return;
  await api(`/api/v1/scenarios/${scenarioId}`, { method: "DELETE" });
  if (state.selectedScenarioId === scenarioId) {
    state.selectedScenarioId = null;
    state.selectedTurnId = null;
    state.scenarioView = "project-detail";
    resetScenarioDetailForm();
    resetTurnForm();
  }
  showToast("시나리오를 삭제했습니다.");
  await refreshData();
}

async function handleTurnSubmit(event) {
  event.preventDefault();
  if (!state.selectedScenarioId) throw new Error("먼저 시나리오를 선택하세요.");
  const form = event.currentTarget;
  const payload = {
    turn_no: Number(form.turn_no.value),
    speaker: form.speaker.value || "user",
    user_input: form.user_input.value,
    context_patch: safeJsonParse(form.context_patch.value, {}),
    expected_behaviors: safeJsonParse(form.expected_behaviors.value, []),
    forbidden_behaviors: safeJsonParse(form.forbidden_behaviors.value, []),
    red_flags: safeJsonParse(form.red_flags.value, []),
    evaluation_criteria: safeJsonParse(form.evaluation_criteria.value, {}),
    reference_answer: form.reference_answer.value || null,
    stop_if_matched: form.stop_if_matched.checked,
  };

  if (form.turn_id.value) {
    await api(`/api/v1/scenario-turns/${form.turn_id.value}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    });
    showToast("턴을 수정했습니다.");
  } else {
    await api(`/api/v1/scenarios/${state.selectedScenarioId}/turns`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
    showToast("턴을 추가했습니다.");
  }

  resetTurnForm();
  await refreshData();
}

async function handleRunSubmit(event) {
  event.preventDefault();
  const form = new FormData(event.currentTarget);
  const caseIds = [...document.querySelectorAll('input[name="case_ids"]:checked')].map((input) => input.value);
  if (!caseIds.length) throw new Error("최소 1개 이상의 테스트 케이스를 선택하세요.");
  const result = await api("/api/v1/test-runs", {
    method: "POST",
    body: JSON.stringify({
      run_name: form.get("run_name"),
      prompt_version_id: form.get("prompt_version_id"),
      model_config_id: form.get("model_config_id"),
      judge_model_config_id: form.get("judge_model_config_id"),
      rerun_failed_only: form.get("rerun_failed_only") === "on",
      case_ids: caseIds,
    }),
  });
  $("#runOutput").textContent = JSON.stringify(result, null, 2);
  showToast("단일 테스트 실행이 완료되었습니다.");
  await refreshData();
}

async function runSelectedScenario() {
  if (!state.selectedScenarioId) throw new Error("실행할 시나리오를 선택하세요.");
  const activePrompt = state.prompts.find((item) => item.is_active) || state.prompts[0];
  const activeModel = state.models.find((item) => item.is_active && !item.is_judge_model) || state.models.find((item) => !item.is_judge_model);
  const activeJudge = state.models.find((item) => item.is_active && item.is_judge_model) || state.models.find((item) => item.is_judge_model);
  const result = await api(`/api/v1/scenarios/${state.selectedScenarioId}/run`, {
    method: "POST",
    body: JSON.stringify({
      run_name: `${state.selectedScenarioId}-run-${Date.now()}`,
      prompt_version_id: activePrompt?.id,
      model_config_id: activeModel?.id,
      judge_model_config_id: activeJudge?.id || null,
      max_turn_override: null,
    }),
  });
  $("#scenarioRunOutput").textContent = JSON.stringify(result, null, 2);
  showToast("시나리오 실행이 완료되었습니다.");
  await refreshData();
}

async function activatePrompt(id) {
  await api(`/api/v1/prompt-versions/${id}/activate`, { method: "POST" });
  await refreshData();
}

async function deactivatePrompt(id) {
  await api(`/api/v1/prompt-versions/${id}`, { method: "DELETE" });
  await refreshData();
}

async function activateModel(id) {
  await api(`/api/v1/model-configs/${id}/activate`, { method: "POST" });
  await refreshData();
}

async function deactivateModel(id) {
  await api(`/api/v1/model-configs/${id}`, { method: "DELETE" });
  await refreshData();
}

async function openProject(projectId) {
  state.selectedProjectId = projectId;
  state.selectedScenarioId = null;
  state.selectedTurnId = null;
  state.scenarioView = "project-detail";
  resetScenarioCreateForm();
  await loadScenariosForSelectedProject();
  renderScenarioWorkspace();
}

function openScenario(scenarioId) {
  state.selectedScenarioId = scenarioId;
  state.selectedTurnId = null;
  state.scenarioView = "scenario-detail";
  renderScenarioWorkspace();
}

function editTurn(turnId) {
  state.selectedTurnId = turnId;
  const turn = selectedTurn();
  if (turn) fillTurnForm(turn);
  renderTurnEditorList();
}

async function duplicateTurn(turnId) {
  await api(`/api/v1/scenario-turns/${turnId}/duplicate`, { method: "POST" });
  showToast("턴을 복제했습니다.");
  await refreshData();
}

async function deleteTurn(turnId) {
  if (!window.confirm("턴을 삭제할까요?")) return;
  await api(`/api/v1/scenario-turns/${turnId}`, { method: "DELETE" });
  if (state.selectedTurnId === turnId) resetTurnForm();
  showToast("턴을 삭제했습니다.");
  await refreshData();
}

function setupEvents() {
  $("#refreshAllBtn").addEventListener("click", async () => {
    await refreshData();
    showToast("데이터를 새로고침했습니다.");
  });
  $("#promptForm").addEventListener("submit", async (event) => { try { await handlePromptSubmit(event); } catch (error) { showToast(error.message); } });
  $("#modelForm").addEventListener("submit", async (event) => { try { await handleModelSubmit(event); } catch (error) { showToast(error.message); } });
  $("#projectForm").addEventListener("submit", async (event) => { try { await handleProjectSubmit(event); } catch (error) { showToast(error.message); } });
  $("#scenarioForm").addEventListener("submit", async (event) => { try { await handleScenarioCreateSubmit(event); } catch (error) { showToast(error.message); } });
  $("#scenarioDetailForm").addEventListener("submit", async (event) => { try { await handleScenarioDetailSubmit(event); } catch (error) { showToast(error.message); } });
  $("#turnForm").addEventListener("submit", async (event) => { try { await handleTurnSubmit(event); } catch (error) { showToast(error.message); } });
  $("#runForm").addEventListener("submit", async (event) => { try { await handleRunSubmit(event); } catch (error) { showToast(error.message); } });
  $("#runScenarioBtn").addEventListener("click", async () => { try { await runSelectedScenario(); } catch (error) { showToast(error.message); } });
  $("#cancelTurnEditBtn").addEventListener("click", () => {
    resetTurnForm();
    renderTurnEditorList();
  });
  $("#backToProjectsBtn").addEventListener("click", () => {
    state.scenarioView = "projects";
    state.selectedScenarioId = null;
    state.selectedTurnId = null;
    renderScenarioWorkspace();
  });
  $("#backToScenarioListBtn").addEventListener("click", () => {
    state.scenarioView = "project-detail";
    state.selectedTurnId = null;
    resetTurnForm();
    renderScenarioWorkspace();
  });
  $("#projectDeleteBtn").addEventListener("click", async () => { try { await deleteProject($("#projectForm").project_id.value); } catch (error) { showToast(error.message); } });
  $("#projectResetBtn").addEventListener("click", () => { resetProjectForm(); });
  $("#deleteScenarioBtn").addEventListener("click", async () => { try { await deleteScenario(state.selectedScenarioId); } catch (error) { showToast(error.message); } });
  $("#selectCriticalBtn").addEventListener("click", () => {
    document.querySelectorAll('input[name="case_ids"]').forEach((input) => {
      const item = state.cases.find((testCase) => testCase.case_id === input.value);
      input.checked = item?.severity_level === "critical";
    });
  });
}

window.activatePrompt = activatePrompt;
window.deactivatePrompt = deactivatePrompt;
window.activateModel = activateModel;
window.deactivateModel = deactivateModel;
window.loadRunDetails = loadRunDetails;
window.loadScenarioRunDetails = loadScenarioRunDetails;
window.openProject = openProject;
window.openScenario = openScenario;
window.startProjectEdit = startProjectEdit;
window.editTurn = editTurn;
window.duplicateTurn = duplicateTurn;
window.deleteTurn = deleteTurn;
window.deleteProject = deleteProject;
window.deleteScenario = deleteScenario;

async function main() {
  setupTabs();
  setupEvents();
  resetProjectForm();
  await refreshData();
}

main().catch((error) => showToast(error.message));
