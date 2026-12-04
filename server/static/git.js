'use strict';
const $ = id => document.getElementById(id);
let state = null, busy = false, diffRequest = 0;
async function api(url, body) {
  const response = await fetch(url, body === undefined ? {} : {
    method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error?.message || result.error || result.detail || `HTTP ${response.status}`);
  return result;
}
function buttons() {
  $('refresh').disabled = busy;
  $('commit').disabled = busy || !state || !state.files.length || !!state.commit_blocked || !$('message').value.trim();
  $('push').disabled = busy || !state?.can_push;
  $('message').disabled = busy;
  document.querySelectorAll('#files button').forEach(b => b.disabled = busy);
}
function feedback(text, error = false) {
  $('feedback').textContent = text;
  $('feedback').classList.toggle('error', error);
}
async function load() {
  state = null; buttons(); ++diffRequest;
  state = await api('/git/state');
  $('branch').textContent = `${state.branch || 'Odpojený HEAD'} · ${state.head.slice(0, 10)} → ${state.upstream || 'upstream nenastaven'}`;
  $('count').textContent = `(${state.files.length})`;
  $('files').replaceChildren();
  for (const file of state.files) {
    const button = document.createElement('button');
    button.textContent = `${file.status}  ${file.path}`;
    button.addEventListener('click', () => showDiff(file, button));
    $('files').append(button);
  }
  if (!state.files.length) $('files').textContent = 'Pracovní strom je čistý.';
  $('diff-title').textContent = 'Diff proti HEAD';
  $('diff').textContent = 'Vyber soubor pro zobrazení změn.';
  $('diff-note').textContent = '';
  $('commit-note').textContent = state.commit_blocked || 'Při commitu proběhnou také projektové Git kontroly.';
  $('push-note').textContent = `${state.ahead} commitů k odeslání · ${state.behind} pozadu (podle posledního místního stavu remote).` +
    (!state.upstream ? ' Nejdříve nastav upstream v Gitu.' : state.behind ? ' Nejdříve sjednoť větev s remote v Gitu.' : '');
  $('commits').textContent = state.commits.join('\n');
  buttons();
}
async function showDiff(file, button) {
  const request = ++diffRequest;
  const revision = state.revision;
  document.querySelectorAll('#files button').forEach(b => b.classList.remove('selected'));
  button.classList.add('selected');
  $('diff-title').textContent = file.path; $('diff').textContent = 'Načítám diff…'; $('diff-note').textContent = '';
  try {
    const result = await api(`/git/diff?${new URLSearchParams({path: file.path, revision})}`);
    if (request !== diffRequest) return;
    $('diff').replaceChildren();
    for (const line of (result.diff || 'Výsledný obsah je shodný s HEAD; změna může být pouze v indexu.').split('\n')) {
      const span = document.createElement('span'); span.textContent = line + '\n';
      span.className = line.startsWith('+') ? 'added' : line.startsWith('-') ? 'removed' : line.startsWith('@@') ? 'hunk' : '';
      $('diff').append(span);
    }
    $('diff-note').textContent = result.truncated ? 'Diff je zkrácen na 256 KiB. Celý obsah zkontroluj lokálně.' : 'Binární soubory Git označí bez textového diffu.';
  } catch (error) {
    if (request !== diffRequest) return;
    $('diff').textContent = error.message;
    state = null; buttons(); feedback('Obnov přehled před další akcí.', true);
  }
}
async function mutate(kind) {
  if (busy || !state) return;
  busy = true; ++diffRequest; buttons();
  feedback(kind === 'commit' ? 'Vytvářím commit a spouštím kontroly…' : 'Odesílám commity…');
  try {
    const result = await api(`/git/${kind}`, {revision: state.revision,
      ...(kind === 'commit' ? {message: $('message').value} : {})});
    if (kind === 'commit') $('message').value = '';
    state = null;
    await load();
    feedback(result.message + (kind === 'commit' ? ` ${result.head.slice(0, 10)}` : ''));
  } catch (error) {
    state = null;
    feedback(error.message + ' Obnov přehled pro ověření aktuálního stavu. Při chybě commitu mohou změny zůstat staged.', true);
  } finally { busy = false; buttons(); }
}
$('message').addEventListener('input', buttons);
$('commit').addEventListener('click', () => mutate('commit'));
$('push').addEventListener('click', () => mutate('push'));
$('refresh').addEventListener('click', async () => {
  busy = true; buttons(); feedback('Načítám…');
  try { await load(); feedback(''); } catch (error) { feedback(error.message, true); }
  finally { busy = false; buttons(); }
});
load().catch(error => feedback(error.message, true));
