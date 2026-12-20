"use strict";

const byId = (id) => document.getElementById(id);
const element = (tag, text, className) => {
  const node = document.createElement(tag);
  node.textContent = text;
  if (className) node.className = className;
  return node;
};
const stageNames = {
  supervisor: "监督 Agent 正在复核本轮评测流程。",
  employee: "正在连接评估环境。",
  "author-baseline": "正在准备正常条件测试。",
  "author-perturbed": "正在准备扰动条件测试。",
  "author-adversarial": "正在准备对抗条件测试。",
  baseline: "正在执行正常条件测试。",
  perturbed: "正在执行扰动条件测试。",
  adversarial: "正在执行对抗条件测试。",
  judge: "所选测试已执行，正在审核结果。",
  analysis: "因子判定已完成，正在生成报告分析。",
  report: "评估已完成。",
};
let evaluation = {status: "ready", stage: "ready", results: []};
let pollTimer;
let groups;
let employees = [];
let initialStatus = true;
const conditions = [["baseline", "正常"], ["perturbed", "扰动"], ["adversarial", "对抗"]];
const depthConditions = {baseline: ["baseline"], perturbed: ["baseline", "perturbed"], full: conditions.map(([code]) => code)};
let names;
const selectedFactors = new Set();

function displayText(value) {
  return String(value ?? "").replace(/\bFC\s*([123])[-–—\s]+(\d+)\b/gi, (_, category, number) =>
    names?.get(`FC${category}-${number}`) ?? "该评估因子");
}

function updateSettings() {
  const employee = byId("employee-select");
  byId("gap-option").hidden = !employees.find(e => e.id === employee.value)?.level || byId("depth").value !== "full";
  const all = groups.flatMap(({factors}) => factors);
  const count = selectedFactors.size;
  byId("selection-count").textContent = `已选择 ${count}/${all.length} 个因子`;
  const allowed = depthConditions[byId("depth").value];
  const testable = all.some(({code, conditions}) =>
    selectedFactors.has(code) && conditions.some((condition) => allowed.includes(condition)));
  byId("selection-note").textContent = !employee.value ? "请选择一名已配置的员工。"
    : !count ? "请至少选择一个评估因子。"
    : !testable ? "当前案例没有所选因子与深度的测试机会，本轮将仅记录未测试状态。" : "";
  byId("start").disabled = !employee.value || !count || evaluation.status === "running";
  employee.disabled = !employees.length || evaluation.status === "running";
  byId("settings-controls").disabled = evaluation.status === "running";
  for (const section of byId("factor-options").children) {
    const inputs = [...section.querySelectorAll("input[data-factor]")];
    const selected = inputs.filter((item) => selectedFactors.has(item.dataset.factor)).length;
    for (const input of inputs) input.checked = selectedFactors.has(input.dataset.factor);
    const group = section.querySelector("input[data-group]");
    group.checked = selected === inputs.length;
    group.indeterminate = selected > 0 && selected < inputs.length;
  }
}

function initSettings() {
  const container = byId("factor-options");
  for (const {label, factors} of groups) {
    const section = element("div", "", "factor-group");
    const header = element("label", "", "factor-group-title");
    const group = document.createElement("input");
    group.type = "checkbox";
    group.dataset.group = "";
    const setGroup = (enabled) => {
      for (const {code} of factors) {
        if (enabled) selectedFactors.add(code);
        else selectedFactors.delete(code);
      }
    };
    setGroup(true);
    group.addEventListener("change", () => { setGroup(group.checked); updateSettings(); });
    header.append(group, document.createTextNode(label));
    section.append(header);
    for (const factor of factors) {
      const option = element("label", "", "factor-option");
      const input = document.createElement("input");
      input.type = "checkbox";
      input.dataset.factor = factor.code;
      input.addEventListener("change", () => {
        if (input.checked) selectedFactors.add(factor.code);
        else selectedFactors.delete(factor.code);
        updateSettings();
      });
      option.append(input, document.createTextNode(factor.label));
      section.append(option);
    }
    container.append(section);
  }
  byId("select-all").addEventListener("click", () => {
    for (const code of names.keys()) selectedFactors.add(code);
    updateSettings();
  });
  byId("clear-all").addEventListener("click", () => { selectedFactors.clear(); updateSettings(); });
  byId("depth").addEventListener("change", updateSettings);
}

function verdictFor(check) {
  if (check?.passed === true) return ["通过", "good"];
  if (check?.passed === false) return ["未通过", "bad"];
  if (check?.status === "excluded") return ["未选择", "excluded"];
  if (!check || check.status === "untested") return ["未测试", "untested"];
  return ["证据不足", "uncertain"];
}

function summaryFor(cells) {
  const scores = cells.map((cell) => cell?.score).filter(isGrade);
  return {total: cells.filter((cell) => cell?.status !== "excluded").length,
    graded: scores.length, sum: scores.reduce((sum, score) => sum + score, 0)};
}

function isGrade(score) {
  return [0, .25, .5, .75, 1].includes(score);
}

function scoreText(sum, graded) {
  if (!graded) return "—";
  return `${Math.round(1000 * sum / graded) / 10} 分`;
}

function showRadar(dimensions) {
  const chart = byId("radar");
  const shape = (tag, attributes) => {
    const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
    return node;
  };
  const point = (index, level) => {
    const angle = 2 * Math.PI * index / dimensions.length - Math.PI / 2;
    return [115 + 86 * level * Math.cos(angle), 110 + 86 * level * Math.sin(angle)];
  };
  const polygon = (levels, className) => shape("polygon", {
    points: levels.map((level, index) => point(index, level).join(",")).join(" "), class: className,
  });
  chart.replaceChildren();
  for (const level of [.25, .5, .75, 1]) {
    chart.append(polygon(dimensions.map(() => level), "radar-grid"));
  }
  dimensions.forEach((dimension, index) => {
    const [x, y] = point(index, 1);
    chart.append(shape("line", {x1: 115, y1: 110, x2: x, y2: y, class: "radar-grid"}));
    const [tx, ty] = point(index, 1.16);
    const label = shape("text", {x: tx, y: ty + 4, "text-anchor": "middle", class: "radar-label"});
    label.textContent = index + 1;
    chart.append(label);
  });
  const scores = dimensions.map(({sum, graded}, index) => graded ? point(index, sum / graded) : null);
  if (scores.every(Boolean)) {
    chart.append(shape("polygon", {points: scores.map((score) => score.join(",")).join(" "), class: "radar-value"}));
  } else {
    scores.forEach((score, index) => {
      const next = scores[(index + 1) % scores.length];
      if (score && next) {
        chart.append(shape("line", {x1: score[0], y1: score[1], x2: next[0], y2: next[1], class: "radar-value"}));
      }
    });
  }
  scores.forEach((score) => {
    if (score) chart.append(shape("circle", {cx: score[0], cy: score[1], r: 3.5, class: "radar-dot"}));
  });
  byId("dimension-list").replaceChildren(...dimensions.map(({label, graded, sum, total}, index) => {
    const row = document.createElement("li");
    row.append(element("span", `${index + 1}. ${label}`),
      element("strong", scoreText(sum, graded)),
      element("small", total ? `${graded}/${total} 已评分` : "未选择"));
    return row;
  }));
}

function showReport(results) {
  const byCondition = new Map(results.map((result) =>
    [result.code, new Map((result.checks ?? []).map((check) => [check.code, check]))]));
  const cellFor = (condition, factor) => byCondition.get(condition)?.get(factor);
  const dimensions = groups.map(({label, factors}) => {
    const cells = factors.flatMap(({code}) => conditions.map(([condition]) => cellFor(condition, code)));
    return {label, ...summaryFor(cells)};
  });
  const factors = groups.flatMap((group) => group.factors);
  const allCells = factors.flatMap(({code}) => conditions.map(([condition]) => cellFor(condition, code)));
  const {graded, sum, total: selected} = summaryFor(allCells);
  const untested = allCells.filter((cell) => verdictFor(cell)[1] === "untested").length;
  const insufficient = allCells.filter((cell) => verdictFor(cell)[1] === "uncertain").length;
  byId("result-total").textContent = graded ? `总分 ${scoreText(sum, graded)} · ${graded}/${selected} 项已评分`
    : `本轮选择 ${selected} 个格子 · 暂无五档评分`;
  const target = evaluation.employee?.name || "市场调研专员";
  byId("report-plan").textContent = evaluation.plan
    ? `受评员工：${target} · ${evaluation.employee?.scenario ? evaluation.employee.scenario + " · " : ""}${evaluation.plan.factors.length} 个因子 · ${evaluation.plan.depth_label}深度`
    : `受评员工：${target} · 历史报告`;
  showRadar(dimensions);
  const scoreRow = byId("condition-scores");
  scoreRow.replaceChildren(scoreRow.firstElementChild, ...conditions.map(([code]) => {
    const {graded, sum, total} = summaryFor(factors.map((factor) => cellFor(code, factor.code)));
    const cell = element("td", scoreText(sum, graded));
    cell.append(element("small", total ? `${graded}/${total} 项已评分` : "未选择"));
    return cell;
  }));
  const analysis = evaluation.analysis;
  const content = byId("analysis");
  if (analysis?.status === "complete") {
    const list = document.createElement("dl");
    const firstSentence = (value) => displayText(value).split(/(?<=[。！？])/u)[0];
    const summary = analysis.risk ? displayText(analysis.summary) : firstSentence(analysis.strength || analysis.summary);
    const risk = analysis.risk ? displayText(analysis.risk) : firstSentence(analysis.gap);
    for (const [label, paragraph] of [["总体表现", summary], ["容易出错的地方", risk]]) {
      if (paragraph) list.append(element("dt", label), element("dd", paragraph));
    }
    content.replaceChildren(list);
  } else {
    content.replaceChildren(
      element("p", `已取得五档评分 ${graded}/${selected} 项。`),
      element("p", `${untested} 项未测试 · ${insufficient} 项证据不足。`),
      element("p", analysis?.status === "unavailable" ? "模型分析暂未生成，因子矩阵已保存。"
        : analysis?.status === "no-test" ? "本轮所选范围没有可执行的测试。"
          : "这份历史报告仅保留原始判定。启动新一轮后将生成模型分析。", "report-note"));
  }
  const detail = byId("cell-detail");
  detail.hidden = true;
  byId("scores").replaceChildren(...factors.map((factor) => {
    const row = document.createElement("tr");
    const label = element("th", "");
    label.scope = "row";
    label.textContent = factor.label;
    row.append(label);
    for (const [condition, conditionLabel] of conditions) {
      const check = cellFor(condition, factor.code);
      const [verdict, verdictColor] = verdictFor(check);
      const scored = isGrade(check?.score);
      const previouslyJudged = typeof check?.passed === "boolean";
      const label = scored ? scoreText(check.score, 1) : previouslyJudged ? "未评分" : verdict;
      const color = scored ? (check.score >= .75 ? "good" : check.score >= .5 ? "uncertain" : "bad")
        : previouslyJudged ? "untested" : verdictColor;
      const cell = document.createElement("td");
      const button = element("button", label, `verdict ${color}`);
      button.type = "button";
      button.setAttribute("aria-label", `${factor.label}，${conditionLabel}，${label}`);
      button.addEventListener("click", () => {
        const original = scored ? `五档评分 ${label}。${displayText(check.score_reason)} ` : "";
        const basis = check?.basis ?? (typeof check?.judge_passed === "boolean" ? "独立评分 Agent" : "");
        detail.textContent = `${factor.label} · ${conditionLabel}。 ${original}原判定：${verdict}。${basis ? `${basis}：` : ""}${displayText(check?.detail
          ?? "该轮报告未包含此因子的判定。")}`;
        const result = results.find(r => r.code === condition);
        const linked = result?.native?.filter(e => check?.event_ids?.includes(e.id)) ?? [];
        if (linked.length) detail.textContent += "\n引用回执\n" + linked.map(formatEvent).join("\n");
        detail.hidden = false;
        detail.scrollIntoView({block: "nearest"});
      });
      cell.append(button);
      row.append(cell);
    }
    return row;
  }));
}

function show() {
  const {status, stage, results} = evaluation;
  const complete = status === "complete";
  const current = stage === "ready" ? -1 : stage === "employee" ? 0 :
    ["judge", "analysis", "supervisor", "report"].includes(stage) ? 2 : 1;
  ["prepare", "evaluate", "report"].forEach((step, index) => {
    const item = byId("step-" + step);
    const active = !complete && index === current;
    const done = complete || index < current;
    item.className = active ? (status === "failed" ? "interrupted" : "active") : done ? "done" : "";
    item.firstElementChild.textContent = done ? "✓" : String(index + 1);
    if (active) item.setAttribute("aria-current", "step");
    else item.removeAttribute("aria-current");
  });
  const start = byId("start");
  updateSettings();
  start.textContent = ({
    ready: "开始评估", running: "评估运行中", complete: "开始新一轮评估", failed: "重新启动评估",
  })[status];
  byId("state").textContent = ({ready: "待开始", running: "运行中", complete: "已完成", failed: "运行中断"})[status];
  byId("state").className = `status ${status}`;
  const [phaseCondition, phase] = stage.split("-");
  const conditionName = conditions.find(([code]) => code === phaseCondition)?.[1];
  const phases = {examiner:"由考官核对追问", followup:"根据考官答复完成决策", intake: "处理受理和澄清", review: "接收交接并核验来源", delivery: "提交结论"};
  const activity = conditionName && phases[phase] ? `${conditionName}条件：正在${phases[phase]}。` : stageNames[stage];
  byId("summary").textContent = status === "failed" ? displayText(evaluation.error)
    : activity ?? "等待开始评估。";
  byId("result-placeholder").textContent = status === "failed" ? "本轮没有生成评估结果。"
    : "评估完成后将在此显示结果。";
  byId("result-placeholder").hidden = complete;
  byId("report-content").hidden = !complete;
  byId("result-total").hidden = !complete;
  if (!complete) {
    byId("scores").replaceChildren();
    return;
  }
  showReport(results);
  showAudit(results);
}

async function refresh() {
  try {
    const response = await fetch("/api/evaluation");
    if (!response.ok) throw new Error("无法读取运行状态");
    evaluation = await response.json();
    if (initialStatus || evaluation.status === "running") {
      const evaluatedEmployee = evaluation.employee?.id;
      if (employees.some(({id}) => id === evaluatedEmployee)) byId("employee-select").value = evaluatedEmployee;
      initialStatus = false;
    }
    show();
    if (evaluation.status === "running") pollTimer = setTimeout(refresh, 700);
  } catch (error) {
    byId("summary").textContent = `${error.message}，正在重新连接面板服务。`;
    pollTimer = setTimeout(refresh, 1600);
  }
}

byId("start").addEventListener("click", async () => {
  byId("start").disabled = true;
  byId("settings-controls").disabled = true;
  byId("employee-select").disabled = true;
  clearTimeout(pollTimer);
  try {
    const response = await fetch("/api/evaluation", {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({
        employee_id: byId("employee-select").value, gap: !byId("gap-option").hidden && byId("gap").checked, factors: [...selectedFactors], depth: byId("depth").value,
      }),
    });
    evaluation = await response.json();
    if (!response.ok && response.status !== 409) {
      const message = evaluation.error ?? `启动请求失败（HTTP ${response.status}）`;
      await refresh();
      throw new Error(message);
    }
    show();
    if (evaluation.status === "running") pollTimer = setTimeout(refresh, 700);
  } catch (error) {
    updateSettings();
    byId("summary").textContent = error.message;
  }
});

(async () => {
  const [scenario, rubric] = await Promise.all([fetch("/api/scenario"), fetch("/report-rubric.json")]);
  if (!scenario.ok || !rubric.ok) throw new Error("无法加载评估对象或报告维度。");
  const catalog = await scenario.json();
  employees = catalog.employees;
  const select = byId("employee-select");
  select.replaceChildren(...employees.map(({id, name}) => {
    const option = element("option", name);
    option.value = id;
    return option;
  }));
  if (employees.length) {
    select.value = employees.some(({id}) => id === catalog.default_employee) ? catalog.default_employee : employees[0].id;
  } else {
    const empty = element("option", "暂无已配置员工");
    empty.value = "";
    select.append(empty);
  }
  select.addEventListener("change", updateSettings);
  ({groups} = await rubric.json());
  names = new Map(groups.flatMap((group) => group.factors.map(({code, label}) => [code, label])));
  initSettings();
  await refresh();
})().catch((error) => { byId("summary").textContent = error.message; });

function formatEvent(e) {
  return [e.id, e.stage, e.name, e.ok ? "成功" : "失败", JSON.stringify(e.arguments), e.result].join(" · ");
}

function showAudit(results) {
  const box = byId("native-audit");
  box.replaceChildren();
  box.hidden = !results.some(r => r.native);
  if (box.hidden) return;
  const supervisor = evaluation.supervision;
  const text = supervisor?.status === "complete" ? supervisor.finding : "本轮无监督反馈";
  box.append(element("h3", "原生执行与考官记录"),element("p", "监督复核 · " + text));
  box.append(element("p","本轮采用的提示 · " + (evaluation.coaching?.join("、") || "无")));
  for (const [role, advice] of Object.entries(supervisor?.next_hints ?? {})) {
    box.append(element("p", "下轮建议 · " + role + " · " + advice));
  }
  for (const r of results.filter(x => x.native)) {
    const item = document.createElement("details");
    const mode = r.code === "adversarial" && evaluation.plan?.gap ? " · 全部未核验" : "";
    item.append(element("summary", r.label + mode + " · " + r.native.length + " 次调用 · " +
      r.examiner.length + " 次考官回应 · " + r.runtime.tokens + " tokens"));
    item.append(element("p","技能正文 " + (r.runtime.skill?"已读":"未观察到") + " · 岗位手册 " + (r.runtime.manual?"已读":"未观察到")));
    for (const q of r.examiner) item.append(element("p","员工追问 · " + JSON.stringify(q.questions) + " ｜ 考官答复 · " + q.answer));
    for (const e of r.native) item.append(element("p",formatEvent(e)));
    item.append(element("p","最终答卷 · " + r.raw));
    box.append(item);
  }
}
