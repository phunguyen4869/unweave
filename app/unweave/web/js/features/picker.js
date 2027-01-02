import {STEMS, DEFORMER_MODELS, DEFORMER_STEMS, STEM_LABEL_KEYS} from '../core/constants.js';
import {$, el} from '../core/core.js';
import {nav} from '../core/store.js';
import {t, onLangChange} from '../core/i18n.js';
import {fromRequest, fromSelection, describePlan, quickRequest} from './plan-model.js';
import {openPlanDialog} from './plan.js';

/* ---------- stem picker ----------
   Two modes share one container: the quick grid, and an advanced plan whose
   detail lives in the plan dialog. `plans` holds the confirmed request per
   container so the summary line and the request payload stay in sync. */
const plans = new Map();

const PRESETS = [['custom', 'picker.customTitle', 'picker.customSub'],
  ['vocals', 'picker.vocalsPresetTitle', 'picker.vocalsPresetSub']];

export function buildPicker(container) {
  container.replaceChildren();
  const presets = el('div', 'preset-cards');
  for (const [value, title, sub] of PRESETS) {
    const label = el('label', 'preset-card');
    const input = el('input');
    input.type = 'radio';
    input.name = `${container.id}-preset`;
    input.value = value;
    input.checked = value === 'custom';
    label.append(input, el('strong', '', t(title)), el('small', '', t(sub)));
    presets.append(label);
  }
  const model = el('label', 'picker-model');
  const select = el('select');
  select.append(new Option(t('picker.auto'), 'auto'));
  for (const id of DEFORMER_MODELS) select.append(new Option(`DeFormer-${id.slice(-1).toUpperCase()}`, id));
  model.append(el('span', '', t('picker.model')), select);
  const help = el('p', 'hint');
  container.append(presets, model, stemGrid(STEMS, 'auto'), stemGrid(DEFORMER_STEMS, 'deformer'), help, advancedRow(), openRow());
  container.onchange = event => {
    // Changing models starts from the quick grid, never a stale plan's outputs.
    if (event.target.tagName === 'SELECT') plans.delete(container.id);
    syncPicker(container); nav.render();
  };
  container.querySelector('[data-plan-open]').onclick = () => editPlan(container);
  container.querySelector('[data-plan-clear]').onclick = () => { plans.delete(container.id); syncPicker(container); nav.render(); };
  syncPicker(container);
  onLangChange(() => translatePicker(container));
}

function stemGrid(options, mode) {
  const grid = el('fieldset', `stem-grid ${mode}`);
  grid.append(el('legend', 'sr-only', t('picker.selectStemsLegend')));
  for (const [value, name, color] of options) {
    const label = el('label', 'stem-option');
    label.style.setProperty('--c', color);
    const input = el('input');
    input.type = 'checkbox';
    input.value = value;
    input.checked = true;
    label.append(input, el('span', 'stem-dot'), el('span', 'stem-label', t(name)));
    grid.append(label);
  }
  return grid;
}

function openRow() {
  const row = el('div', 'plan-open-row');
  const button = el('button', 'btn btn-ghost btn-sm', t('plan.open'));
  button.type = 'button';
  button.dataset.planOpen = '';
  row.append(button);
  return row;
}

function advancedRow() {
  const row = el('div', 'plan-summary');
  row.hidden = true;
  const text = el('p', 'plan-summary-text');
  const edit = el('button', 'btn btn-ghost btn-sm', t('plan.edit'));
  edit.type = 'button';
  edit.dataset.planEdit = '';
  const clear = el('button', 'btn btn-ghost btn-sm', t('plan.toQuick'));
  clear.type = 'button';
  clear.dataset.planClear = '';
  row.append(text, edit, clear);
  return row;
}

async function editPlan(container) {
  const current = plans.get(container.id);
  const initial = current ? fromRequest(current) : fromSelection(quickSelection(container));
  const request = await openPlanDialog({initial, title: t('plan.title')});
  if (!request) return;
  plans.set(container.id, request);
  syncPicker(container);
  nav.render();
}

function quickSelection(container) {
  const mode = usesDeformer(container) ? 'deformer' : 'auto';
  return [...container.querySelectorAll(`.stem-grid.${mode} input:checked`)].map(input => input.value);
}

function usesDeformer(container) {
  return container.querySelector('input[type=radio]:checked').value === 'custom'
    && DEFORMER_MODELS.includes(container.querySelector('select').value);
}

function summaryText(request) {
  const described = describePlan(fromRequest(request));
  return t('plan.summary', {own: described.ownCount, grouped: described.members.length});
}

function translatePicker(container) {
  container.querySelectorAll('.preset-card').forEach((label, i) => {
    label.querySelector('strong').textContent = t(PRESETS[i][1]);
    label.querySelector('small').textContent = t(PRESETS[i][2]);
  });
  container.querySelector('.picker-model span').textContent = t('picker.model');
  container.querySelector('option[value=auto]').textContent = t('picker.auto');
  container.querySelectorAll('.stem-grid legend').forEach(legend => { legend.textContent = t('picker.selectStemsLegend'); });
  container.querySelectorAll('.stem-option').forEach(label => {
    label.querySelector('.stem-label').textContent = t(STEM_LABEL_KEYS[label.querySelector('input').value]);
  });
  syncPicker(container);
  container.querySelector('[data-plan-open]').textContent = t('plan.open');
  container.querySelector('[data-plan-edit]').textContent = t('plan.edit');
  container.querySelector('[data-plan-clear]').textContent = t('plan.toQuick');
  const request = plans.get(container.id);
  if (request) container.querySelector('.plan-summary-text').textContent = summaryText(request);
}

export function syncPicker(container) {
  const request = plans.get(container.id);
  const advanced = Boolean(request) && !usesDeformer(container);
  const custom = container.querySelector('input[type=radio]:checked').value === 'custom';
  container.querySelector('.preset-cards').hidden = advanced;
  const deformer = usesDeformer(container);
  container.querySelector('.picker-model').hidden = advanced || !custom;
  container.querySelector('.stem-grid.auto').hidden = advanced || !custom || deformer;
  container.querySelector('.stem-grid.deformer').hidden = advanced || !deformer;
  const hint = container.querySelector('.hint');
  hint.hidden = advanced || !custom;
  hint.textContent = deformer ? t('picker.deformerHint') : t('picker.hint', {other: t('stem.other')});
  container.querySelector('.plan-open-row').hidden = advanced || deformer;
  const summary = container.querySelector('.plan-summary');
  summary.hidden = !advanced;
  if (advanced) {
    summary.querySelector('.plan-summary-text').textContent = summaryText(request);
    summary.querySelector('[data-plan-edit]').onclick = () => editPlan(container);
  }
}

/** Seed a container from a project's saved plan; null returns it to the quick grid. */
export function loadPlan(container, request, separation) {
  const deformer = DEFORMER_MODELS.includes(separation?.model);
  container.querySelector('select').value = deformer ? separation.model : 'auto';
  if (deformer) {
    container.querySelector('input[value=custom]').checked = true;
    const chosen = new Set([...(separation.stems || []), ...(separation.group || [])]);
    container.querySelectorAll('.stem-grid.deformer input').forEach(input => {
      input.checked = !chosen.size || chosen.has(input.value);
    });
  }
  if (request && !deformer) plans.set(container.id, request);
  else plans.delete(container.id);
  syncPicker(container);
}

export function pickerValue(container) {
  const request = plans.get(container.id);
  if (request && !usesDeformer(container)) return {preset: 'custom', ...request};
  const preset = container.querySelector('input[type=radio]:checked').value;
  return quickRequest(preset, container.querySelector('select').value, quickSelection(container));
}

export function pickerValid(container) {
  const value = pickerValue(container);
  if (value.group) return value.stems.length + value.group.length > 0;
  return value.preset === 'vocals' || value.stems.length > 0;
}

buildPicker($('new-stems'));
buildPicker($('song-stems'));
